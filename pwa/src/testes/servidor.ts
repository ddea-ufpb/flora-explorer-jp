// Duplo das APIs, com as respostas de CONTRATOS C1, C2 e C10.
import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'

export const API = 'http://127.0.0.1:8080/api'

export const sessao = (token = 'token-1') => ({
  autor_id: '00000000-0000-4000-8000-000000000001',
  token,
  expira_em: new Date(Date.now() + 86_400_000).toISOString(),
})

export const problema = (status: number, detail: string, headers?: Record<string, string>) =>
  HttpResponse.json(
    { type: 'about:blank', title: 'Erro', status, detail },
    { status, headers: { 'Content-Type': 'application/problem+json', ...headers } },
  )

export const servidor = setupServer(
  http.post(`${API}/captura/sessao`, () => HttpResponse.json(sessao(), { status: 201 })),
  http.post(`${API}/captura/registros`, () =>
    HttpResponse.json({ registro_id: 'r-1', status: 'recebido' }, { status: 202 }),
  ),
)
