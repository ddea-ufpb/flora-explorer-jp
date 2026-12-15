import { apagarRegistro, ErroApi, type Especie, lerEspecie, lerRegistro, type Registro } from '../api/cliente'
import { banco, type Captura, type Resumo } from '../armazem/banco'
import { avisarMudanca } from './mudancas'
import { remover } from './fila'
import { sessaoAtual } from './sessao'

/**
 * A sessão que enviou o registro venceu (30 dias, sem renovação). Ele continua no servidor, mas este
 * aparelho não consegue mais lê-lo nem apagá-lo: o resumo guardado não pode ser trocado por "não
 * encontrado".
 */
export class SessaoVencida extends Error {}

async function tokenDe(c: Captura): Promise<string> {
  const sessao = await sessaoAtual()
  if (!sessao || (c.autor_id && c.autor_id !== sessao.autor_id)) throw new SessaoVencida()
  return sessao.token
}

const se401 = (erro: unknown) =>
  erro instanceof ErroApi && erro.status === 401 ? new SessaoVencida() : erro

export interface Conferencia {
  resumo: Resumo
  registro?: Registro
  especie?: Especie
}

export const final = (r: Resumo | undefined) => r !== undefined && r.resultado !== 'pendente'

async function guardarResumo(client_uuid: string, resumo: Resumo): Promise<void> {
  const tx = (await banco()).transaction('capturas', 'readwrite')
  const atual = await tx.store.get(client_uuid)
  const mudou = atual && JSON.stringify(atual.resumo) !== JSON.stringify(resumo)
  if (mudou) await tx.store.put({ ...atual, resumo })
  await tx.done
  if (mudou) avisarMudanca()
}

function resumir(registro: Registro, especie: Especie | undefined): Resumo {
  const ident = registro.identificacao
  if (registro.status === 'rejeitado') return { resultado: 'rejeitado' }
  if (registro.status !== 'processado' || !ident) return { resultado: 'pendente' }
  if (ident.resultado !== 'identificado') return { resultado: ident.resultado }
  return {
    resultado: 'identificado',
    nome_popular: especie?.nome_popular ?? null,
    nome_cientifico: especie?.nome_cientifico ?? ident.nome_sugerido,
  }
}

/** Pergunta ao servidor como está um registro já enviado e guarda o resumo na fila. */
export async function conferir(c: Captura): Promise<Conferencia> {
  if (!c.registro_id) return { resumo: { resultado: 'pendente' } }
  const token = await tokenDe(c)
  let conferencia: Conferencia
  try {
    const registro = await lerRegistro(token, c.registro_id)
    const id = registro.identificacao?.especie_id
    // O nome popular vem do catálogo; sem ele, a tela usa o nome que veio na identificação.
    const especie = id ? await lerEspecie(token, id).catch(() => undefined) : undefined
    conferencia = { registro, especie, resumo: resumir(registro, especie) }
  } catch (erro) {
    if (!(erro instanceof ErroApi && erro.status === 404)) throw se401(erro)
    conferencia = { resumo: { resultado: 'nao_encontrado' } }
  }
  await guardarResumo(c.client_uuid, conferencia.resumo)
  return conferencia
}

/** Apaga no servidor (foto, localização e resultado) e tira da lista. 404 já é o que se quer. */
export async function apagar(c: Captura): Promise<void> {
  if (c.registro_id && c.resumo?.resultado !== 'nao_encontrado') {
    // Sem a sessão não dá para apagar no servidor: a tela não pode dizer que apagou.
    await apagarRegistro(await tokenDe(c), c.registro_id).catch((erro: unknown) => {
      if (!(erro instanceof ErroApi && erro.status === 404)) throw se401(erro)
    })
  }
  await remover(c.client_uuid)
}
