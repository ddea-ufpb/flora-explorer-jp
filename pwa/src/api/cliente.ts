import { PRAZO_CONSULTA_MS, PRAZO_ENVIO_MS } from '../config'

/** Resposta de erro da API (problem+json, CONTRATOS §1 regra 6). */
export class ErroApi extends Error {
  constructor(
    readonly status: number,
    readonly detalhe: string | undefined,
    readonly repetirEmS: number | undefined,
  ) {
    super(`HTTP ${status}`)
  }
}

export interface Registro {
  registro_id: string
  status: 'recebido' | 'processando' | 'processado' | 'rejeitado'
  capturado_em: string
  identificacao: {
    resultado: 'identificado' | 'nao_identificado' | 'rejeitado'
    especie_id: number | null
    nome_sugerido: string | null
    confianca: number | null
  } | null
  foto_url: string | null
}

export interface Especie {
  especie_id: number
  nome_cientifico: string
  nome_popular: string | null
  familia: string | null
  origem: 'nativa' | 'exotica' | 'exotica_invasora'
}

async function pedir(url: string, opcoes: RequestInit, prazo: number): Promise<Response> {
  const resposta = await fetch(url, { ...opcoes, signal: AbortSignal.timeout(prazo) })
  if (resposta.ok) return resposta
  let detalhe: string | undefined
  try {
    const corpo: unknown = await resposta.json()
    if (corpo && typeof corpo === 'object' && 'detail' in corpo && typeof corpo.detail === 'string') {
      detalhe = corpo.detail
    }
  } catch {
    // Erro do nginx vem em HTML: fica sem detalhe.
  }
  const repetir = Number(resposta.headers.get('Retry-After'))
  throw new ErroApi(resposta.status, detalhe, repetir > 0 ? repetir : undefined)
}

const com = (token: string) => ({ Authorization: `Bearer ${token}` })

export async function criarSessao() {
  const resposta = await pedir('/api/captura/sessao', { method: 'POST' }, PRAZO_CONSULTA_MS)
  return (await resposta.json()) as { autor_id: string; token: string; expira_em: string }
}

export async function enviarRegistro(token: string, corpo: FormData) {
  const resposta = await pedir(
    '/api/captura/registros',
    { method: 'POST', headers: com(token), body: corpo },
    PRAZO_ENVIO_MS,
  )
  return (await resposta.json()) as { registro_id: string }
}

export async function lerRegistro(token: string, id: string) {
  const resposta = await pedir(
    `/api/captura/registros/${id}`,
    { headers: com(token) },
    PRAZO_CONSULTA_MS,
  )
  return (await resposta.json()) as Registro
}

export async function apagarRegistro(token: string, id: string) {
  await pedir(
    `/api/captura/registros/${id}`,
    { method: 'DELETE', headers: com(token) },
    PRAZO_CONSULTA_MS,
  )
}

export async function lerEspecie(token: string, id: number) {
  const resposta = await pedir(
    `/api/catalogo/especies/${id}`,
    { headers: com(token) },
    PRAZO_CONSULTA_MS,
  )
  return (await resposta.json()) as Especie
}
