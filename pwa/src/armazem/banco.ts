// IndexedDB: a fila de capturas e a sessão. A página e o service worker usam o mesmo banco; por isso
// o token não fica no localStorage, que o service worker não lê.
import { type DBSchema, type IDBPDatabase, openDB } from 'idb'

export interface Sessao {
  autor_id: string
  token: string
  expira_em: string
}

export interface Resumo {
  /** `nao_encontrado`: o servidor não tem (mais) esse registro para este aparelho. */
  resultado: 'pendente' | 'identificado' | 'nao_identificado' | 'rejeitado' | 'nao_encontrado'
  nome_popular?: string | null
  nome_cientifico?: string | null
}

export interface Captura {
  client_uuid: string
  capturado_em: string
  estado: 'guardada' | 'enviando' | 'enviada' | 'recusada'
  /** Foto e localização só existem até o servidor confirmar o recebimento. */
  foto?: ArrayBuffer
  latitude?: number
  longitude?: number
  precisao_m?: number
  tentativas: number
  /** Antes deste instante (epoch, ms), o envio automático não tenta de novo. */
  proxima_em: number
  /** A última falha veio do servidor: a volta da rede não encurta a espera que ele pediu. */
  falha_servidor?: boolean
  motivo?: string
  registro_id?: string
  /** Sessão que enviou. Com outra, o servidor responde 404 mesmo que o registro exista. */
  autor_id?: string
  resumo?: Resumo
}

interface Esquema extends DBSchema {
  capturas: { key: string; value: Captura }
  chaves: { key: 'sessao'; value: Sessao }
}

let aberto: Promise<IDBPDatabase<Esquema>> | undefined

export function banco(): Promise<IDBPDatabase<Esquema>> {
  aberto ??= openDB<Esquema>('flora', 1, {
    upgrade(db) {
      db.createObjectStore('capturas', { keyPath: 'client_uuid' })
      db.createObjectStore('chaves')
    },
    terminated() {
      aberto = undefined
    },
  }).catch((erro: unknown) => {
    aberto = undefined
    throw erro
  })
  return aberto
}
