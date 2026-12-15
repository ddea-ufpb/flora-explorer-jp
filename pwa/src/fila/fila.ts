// Fila offline (A04, QUESTIONARIO 7.2). O mesmo código roda na página e no service worker.
import { enviarRegistro, ErroApi } from '../api/cliente'
import { banco, type Captura } from '../armazem/banco'
import { ESPERA_ENVIO_MAX_MS, ESPERA_ENVIO_MIN_MS, FOTOS_MAX } from '../config'
import { avisarMudanca } from './mudancas'
import { obterSessao } from './sessao'

/** O servidor não vai aceitar esta captura, por mais que se tente. */
const DEFINITIVOS = new Set([400, 413, 415, 422])

const MOTIVOS: Record<number, string> = {
  413: 'A foto é grande demais para ser enviada.',
  415: 'A foto não pôde ser lida.',
}

export class FilaCheia extends Error {}

export interface NovaCaptura {
  foto: ArrayBuffer
  latitude: number
  longitude: number
  precisao_m: number
  capturado_em: string
}

export async function listar(): Promise<Captura[]> {
  const todas = await (await banco()).getAll('capturas')
  return todas.sort((a, b) => b.capturado_em.localeCompare(a.capturado_em))
}

export const ocupaEspaco = (c: Captura) => c.estado !== 'enviada'

export async function guardar(nova: NovaCaptura): Promise<string> {
  const client_uuid = crypto.randomUUID()
  const tx = (await banco()).transaction('capturas', 'readwrite')
  const ocupadas = (await tx.store.getAll()).filter(ocupaEspaco).length
  if (ocupadas >= FOTOS_MAX) {
    await tx.done
    throw new FilaCheia()
  }
  await Promise.all([
    tx.store.add({ ...nova, client_uuid, estado: 'guardada', tentativas: 0, proxima_em: 0 }),
    tx.done,
  ])
  avisarMudanca()
  return client_uuid
}

export async function remover(client_uuid: string): Promise<void> {
  await (await banco()).delete('capturas', client_uuid)
  avisarMudanca()
}

/** Descarta uma recusada; em outro estado não faz nada, porque pode estar em envio. */
export async function descartar(client_uuid: string): Promise<void> {
  const tx = (await banco()).transaction('capturas', 'readwrite')
  if ((await tx.store.get(client_uuid))?.estado === 'recusada') await tx.store.delete(client_uuid)
  await tx.done
  avisarMudanca()
}

async function gravar(captura: Captura): Promise<void> {
  await (await banco()).put('capturas', captura)
  avisarMudanca()
}

/** 2 s, 4 s, 8 s... até 5 min; um Retry-After maior vale mais. */
export function espera(tentativas: number, repetirEmS = 0): number {
  const recuo = Math.min(ESPERA_ENVIO_MIN_MS * 2 ** Math.max(0, tentativas - 1), ESPERA_ENVIO_MAX_MS)
  return Math.max(recuo, repetirEmS * 1000)
}

function corpoDe(c: Captura): FormData {
  const corpo = new FormData()
  corpo.set('client_uuid', c.client_uuid)
  corpo.set('latitude', String(c.latitude))
  corpo.set('longitude', String(c.longitude))
  corpo.set('precisao_m', String(c.precisao_m))
  corpo.set('capturado_em', c.capturado_em)
  corpo.set('foto', new Blob([c.foto as ArrayBuffer], { type: 'image/jpeg' }), 'planta.jpg')
  return corpo
}

async function enviarComSessao(c: Captura): Promise<string> {
  const sessao = await obterSessao()
  try {
    return (await enviarRegistro(sessao.token, corpoDe(c))).registro_id
  } catch (erro) {
    if (!(erro instanceof ErroApi && erro.status === 401)) throw erro
    const nova = await obterSessao(sessao.token)
    return (await enviarRegistro(nova.token, corpoDe(c))).registro_id
  }
}

/** Envia uma captura. Devolve false se a falha é passageira. */
async function enviarUma(c: Captura): Promise<boolean> {
  await gravar({ ...c, estado: 'enviando' })
  try {
    const registro_id = await enviarComSessao(c)
    // Foto e localização saem do aparelho só agora, com o recebimento confirmado.
    await gravar({
      client_uuid: c.client_uuid,
      capturado_em: c.capturado_em,
      estado: 'enviada',
      tentativas: c.tentativas,
      proxima_em: 0,
      registro_id,
      resumo: { resultado: 'pendente' },
    })
    return true
  } catch (erro) {
    if (erro instanceof ErroApi && DEFINITIVOS.has(erro.status)) {
      const motivo = erro.detalhe ?? MOTIVOS[erro.status] ?? 'O servidor não aceitou esta foto.'
      await gravar({ ...c, estado: 'recusada', motivo })
      return true
    }
    const tentativas = c.tentativas + 1
    const repetir = erro instanceof ErroApi ? erro.repetirEmS : undefined
    await gravar({
      ...c,
      estado: 'guardada',
      tentativas,
      proxima_em: Date.now() + espera(tentativas, repetir),
    })
    return false
  }
}

let correnteLocal: Promise<unknown> = Promise.resolve()

/** Um envio por vez entre todas as abas e o service worker. */
function comTrava<T>(tarefa: () => Promise<T>): Promise<T> {
  if (navigator.locks) return navigator.locks.request('flora-fila', tarefa) as Promise<T>
  const vez = correnteLocal.then(tarefa, tarefa)
  correnteLocal = vez.catch(() => undefined)
  return vez
}

/**
 * Envia as guardadas, da mais antiga para a mais nova, e para na primeira falha passageira.
 * Devolve quando tentar de novo (epoch, ms), ou undefined se não sobrou nada.
 */
export function enviarFila({ forcar = false } = {}): Promise<number | undefined> {
  return comTrava(async () => {
    const db = await banco()
    // Com a trava na mão, "enviando" é sobra de um app fechado no meio do envio.
    const naFila = (c: Captura) => c.estado === 'guardada' || c.estado === 'enviando'
    const pendentes = (await listar()).filter(naFila).reverse()
    for (const { client_uuid } of pendentes) {
      const c = await db.get('capturas', client_uuid)
      if (!c || !naFila(c)) continue
      if (!forcar && c.proxima_em > Date.now()) continue
      if (!(await enviarUma(c))) break
    }
    const restantes = (await listar()).filter(naFila).map((c) => c.proxima_em)
    return restantes.length ? Math.min(...restantes) : undefined
  })
}
