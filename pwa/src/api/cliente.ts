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

export type Origem = 'nativa' | 'exotica' | 'exotica_invasora'

interface EspecieBase {
  especie_id: number
  nome_cientifico: string
  nome_popular: string | null
  familia: string | null
  origem: Origem
}

export interface Especie extends EspecieBase {
  bioma: string | null
  registros_meus: number
  registros_todos: number
  fonte: string
}

export interface EspecieMinha extends EspecieBase {
  registros: number
  primeira_descoberta_em: string
  primeiro_registro_id: string
}

export interface MeuCatalogo {
  total_especies: number
  sem_especie: number
  inclui_sinteticos: boolean
  especies: EspecieMinha[]
}

export interface EspecieDaCidade extends EspecieBase {
  registros: number
  exploradores: number
}

export interface CatalogoDaCidade {
  total_especies: number
  por_origem: Record<Origem, number>
  inclui_sinteticos: boolean
  especies: EspecieDaCidade[]
}

export interface EspecieNaCelula {
  /** Nulo quando a espécie está fora do catálogo da Paraíba (só na referência do GBIF). */
  especie_id: number | null
  nome_cientifico: string
  origem: Origem | null
  registros: number
}

/** As contagens por origem são de registros, não de espécies (CONTRATOS C11). */
export interface DadosDaCelula {
  celula: string
  registros: number
  especies: number
  nativas: number
  exoticas: number
  invasoras: number
  sem_origem: number
  sem_especie: number
  lista: EspecieNaCelula[]
}

export interface Celula {
  id: string
  geometry: { type: 'Polygon'; coordinates: [number, number][][] }
  properties: DadosDaCelula
}

export interface CamadaExploradores {
  k_minimo: number
  inclui_sinteticos: boolean
  features: Celula[]
}

export interface CamadaReferencia {
  atribuicao: { texto: string; url: string; consulta_em: string }
  features: Celula[]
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

async function ler<T>(url: string, token?: string): Promise<T> {
  const resposta = await pedir(url, token ? { headers: com(token) } : {}, PRAZO_CONSULTA_MS)
  return (await resposta.json()) as T
}

export const lerMeuCatalogo = (token: string) => ler<MeuCatalogo>('/api/catalogo/meu', token)

export const lerCatalogoDaCidade = (token: string) =>
  ler<CatalogoDaCidade>('/api/catalogo/coletivo', token)

const filtro = (origem?: Origem) => (origem ? `?origem=${origem}` : '')

/** O mapa é público: vai sem o token. */
export const lerCelulas = (origem?: Origem) =>
  ler<CamadaExploradores>(`/api/mapa/celulas${filtro(origem)}`)

export const lerReferencia = (origem?: Origem) =>
  ler<CamadaReferencia>(`/api/mapa/referencia${filtro(origem)}`)
