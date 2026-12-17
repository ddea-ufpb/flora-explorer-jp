import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'

import { banco } from '../armazem/banco'
import { API, problema, servidor, sessao } from '../testes/servidor'
import { lerComSessao, lerDaPessoa, obterSessao, SessaoVencida } from './sessao'
import { comTrava } from './trava'

function contarSessoes() {
  const feitas: string[] = []
  servidor.use(
    http.post(`${API}/captura/sessao`, () => {
      const nova = sessao(`token-${feitas.length + 1}`)
      feitas.push(nova.token)
      return HttpResponse.json(nova, { status: 201 })
    }),
  )
  return feitas
}

test('pedidos ao mesmo tempo criam uma sessão só', async () => {
  const feitas = contarSessoes()
  const todas = await Promise.all([obterSessao(), obterSessao(), lerComSessao((t) => Promise.resolve({ token: t }))])
  expect(new Set(todas.map((s) => ('dados' in s ? s.dados.token : s.token)))).toEqual(new Set(['token-1']))
  expect(feitas).toHaveLength(1)
})

test('a leitura não espera um envio preso na fila', async () => {
  contarSessoes()
  let soltar: () => void = () => undefined
  const envio = comTrava('flora-fila', () => new Promise<void>((ok) => (soltar = ok)))
  await expect(lerComSessao((t) => Promise.resolve(t))).resolves.toMatchObject({ dados: 'token-1' })
  soltar()
  await envio
})

test('leitura recusada usa uma sessão provisória e não troca a da pessoa', async () => {
  contarSessoes()
  const usados: string[] = []
  servidor.use(
    http.get(`${API}/catalogo/coletivo`, ({ request }) => {
      const token = request.headers.get('Authorization') ?? ''
      usados.push(token)
      return token === 'Bearer token-1' ? problema(401, 'não') : HttpResponse.json({})
    }),
  )
  const { lerCatalogoDaCidade } = await import('../api/cliente')
  await lerComSessao(lerCatalogoDaCidade)
  expect(usados).toEqual(['Bearer token-1', 'Bearer token-2'])
  expect((await (await banco()).get('chaves', 'sessao'))?.token).toBe('token-1')
})

test('o que é da pessoa: nunca teve sessão é vazio; vencida ou recusada é erro, sem criar outra', async () => {
  const feitas = contarSessoes()
  const ler = () => Promise.resolve('dados')
  await expect(lerDaPessoa(ler)).resolves.toBeNull()

  const db = await banco()
  await db.put('chaves', { ...sessao(), expira_em: '2020-01-01T00:00:00Z' }, 'sessao')
  await expect(lerDaPessoa(ler)).rejects.toBeInstanceOf(SessaoVencida)

  await db.put('chaves', sessao(), 'sessao')
  servidor.use(http.get(`${API}/catalogo/meu`, () => problema(401, 'não')))
  const { lerMeuCatalogo } = await import('../api/cliente')
  await expect(lerDaPessoa(lerMeuCatalogo)).rejects.toBeInstanceOf(SessaoVencida)
  expect(feitas).toEqual([])
})
