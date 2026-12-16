import { criarSessao } from '../api/cliente'
import { banco, type Sessao } from '../armazem/banco'

const vencida = (s: Sessao) => !(Date.parse(s.expira_em) > Date.now())

export async function sessaoAtual(): Promise<Sessao | undefined> {
  const sessao = await (await banco()).get('chaves', 'sessao')
  return sessao && !vencida(sessao) ? sessao : undefined
}

/**
 * Cria a sessão no primeiro envio. Só é chamada dentro da trava da fila: duas sessões criadas ao
 * mesmo tempo dividiriam os registros do aparelho entre dois autores.
 */
export async function obterSessao(recusada?: string): Promise<Sessao> {
  const atual = await sessaoAtual()
  if (atual && atual.token !== recusada) return atual
  const nova = await criarSessao()
  await (await banco()).put('chaves', nova, 'sessao')
  return nova
}
