import { criarSessao, ErroApi } from '../api/cliente'
import { banco, type Sessao } from '../armazem/banco'
import { comTrava } from './trava'

const vencida = (s: Sessao) => !(Date.parse(s.expira_em) > Date.now())

/**
 * A sessão deste aparelho venceu (30 dias, sem renovação) ou foi recusada. O que ela registrou
 * continua no servidor, mas este aparelho não consegue mais ler nem apagar.
 */
export class SessaoVencida extends Error {}

/** A sessão guardada, se ainda vale. Quem precisa saber se ela venceu usa `sessaoGuardada`. */
export async function sessaoAtual(): Promise<Sessao | undefined> {
  const sessao = await sessaoGuardada()
  return sessao && !vencida(sessao) ? sessao : undefined
}

/** A sessão guardada, mesmo vencida; `undefined` se este aparelho nunca teve uma. */
export async function sessaoGuardada(): Promise<Sessao | undefined> {
  return (await banco()).get('chaves', 'sessao')
}

/**
 * Devolve a sessão, e cria uma se preciso. A trava é só dela: duas sessões criadas ao mesmo tempo
 * dividiriam os registros do aparelho entre dois autores, e a trava da fila pode durar minutos.
 */
export function obterSessao(recusada?: string): Promise<Sessao> {
  return comTrava('flora-sessao', async () => {
    const atual = await sessaoAtual()
    if (atual && atual.token !== recusada) return atual
    const nova = await criarSessao()
    await (await banco()).put('chaves', nova, 'sessao')
    return nova
  })
}

/** Só na memória, para quando a guardada for recusada antes de vencer. */
let provisoria: Sessao | undefined

/**
 * Leitura igual para todos, que só precisa de uma sessão qualquer. Se a guardada for recusada antes de
 * vencer, lê com uma provisória: trocar a guardada cortaria a pessoa dos próprios registros, talvez
 * por uma falha passageira do catálogo.
 */
export async function lerComSessao<T>(
  ler: (token: string) => Promise<T>,
): Promise<{ autor_id: string; dados: T }> {
  const com = async (s: Sessao) => ({ autor_id: s.autor_id, dados: await ler(s.token) })
  const sessao = await obterSessao()
  try {
    return await com(sessao)
  } catch (erro) {
    if (!(erro instanceof ErroApi && erro.status === 401)) throw erro
  }
  const outra = await comTrava('flora-sessao', async () => {
    if (!provisoria || vencida(provisoria)) provisoria = await criarSessao()
    return provisoria
  })
  try {
    return await com(outra)
  } catch (erro) {
    provisoria = undefined
    throw erro
  }
}

/** Leitura do que é desta pessoa: outra sessão mostraria um vazio falso, então nunca cria uma. */
export async function lerDaPessoa<T>(
  ler: (token: string) => Promise<T>,
): Promise<{ autor_id: string; dados: T } | null> {
  const sessao = await sessaoGuardada()
  if (!sessao) return null
  if (vencida(sessao)) throw new SessaoVencida()
  try {
    return { autor_id: sessao.autor_id, dados: await ler(sessao.token) }
  } catch (erro) {
    throw erro instanceof ErroApi && erro.status === 401 ? new SessaoVencida() : erro
  }
}
