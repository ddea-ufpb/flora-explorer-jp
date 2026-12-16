import { http, HttpResponse } from 'msw'
import { expect, test, vi } from 'vitest'

import { banco } from '../armazem/banco'
import { ESPERA_ENVIO_MAX_MS, FOTOS_MAX } from '../config'
import { API, problema, servidor, sessao } from '../testes/servidor'
import { descartar, enviarFila, espera, FilaCheia, guardar, listar } from './fila'

const nova = (minuto = 0) => ({
  foto: new Uint8Array([0xff, 0xd8, 0xff, minuto]).buffer,
  latitude: -7.1195,
  longitude: -34.8631,
  precisao_m: 12,
  capturado_em: new Date(Date.UTC(2026, 11, 15, 12, minuto)).toISOString(),
})
const uma = async () => {
  const [c] = await listar()
  if (!c) throw new Error('fila vazia')
  return c
}

/** Servidor que se comporta como a captura: o mesmo client_uuid devolve o mesmo registro. */
function capturaReal({ perderRespostas = 0, demoraMs = 0 } = {}) {
  const registros = new Map<string, string>()
  const ordem: string[] = []
  let perder = perderRespostas
  servidor.use(
    http.post(`${API}/captura/registros`, async ({ request }) => {
      const corpo = await request.formData()
      const id = String(corpo.get('client_uuid'))
      if (demoraMs) await new Promise((ok) => setTimeout(ok, demoraMs))
      const repetido = registros.has(id)
      if (!repetido) {
        registros.set(id, `r-${registros.size + 1}`)
        ordem.push(String(corpo.get('capturado_em')))
      }
      if (perder-- > 0) return HttpResponse.error()
      return HttpResponse.json(
        { registro_id: registros.get(id), status: 'recebido' },
        { status: repetido ? 200 : 202 },
      )
    }),
  )
  return { registros, ordem }
}

test('guardar grava antes de qualquer envio', async () => {
  const pedidos = vi.fn()
  servidor.events.on('request:start', pedidos)
  await guardar(nova())
  expect(await uma()).toMatchObject({ estado: 'guardada', latitude: -7.1195, precisao_m: 12 })
  expect(pedidos).not.toHaveBeenCalled()
  servidor.events.removeAllListeners()
})

test('envia da mais antiga para a mais nova e apaga foto e localização do aparelho', async () => {
  const { ordem } = capturaReal()
  await guardar(nova(5))
  await guardar(nova(1))
  expect(await enviarFila()).toBeUndefined()
  expect(ordem).toEqual([nova(1).capturado_em, nova(5).capturado_em])
  for (const c of await listar()) {
    expect(c.estado).toBe('enviada')
    expect(c.registro_id).toBeDefined()
    expect(c).not.toHaveProperty('foto')
    expect(c).not.toHaveProperty('latitude')
    expect(c).not.toHaveProperty('longitude')
    expect(c).not.toHaveProperty('precisao_m')
  }
})

test('resposta perdida de um envio aceito não cria outro registro', async () => {
  const { registros } = capturaReal({ perderRespostas: 1 })
  await guardar(nova())
  expect(await enviarFila()).toBeGreaterThan(Date.now())
  expect(await uma()).toMatchObject({ estado: 'guardada', tentativas: 1 })
  expect((await uma()).foto).toBeDefined()
  expect(await enviarFila({ forcar: true })).toBeUndefined()
  expect(registros.size).toBe(1)
  expect(await uma()).toMatchObject({ estado: 'enviada', registro_id: 'r-1' })
})

test('dois envios ao mesmo tempo mandam cada foto uma vez', async () => {
  const { registros } = capturaReal({ demoraMs: 20 })
  let pedidos = 0
  servidor.events.on('request:start', ({ request }) => {
    if (request.url.endsWith('/registros')) pedidos += 1
  })
  await guardar(nova(1))
  await guardar(nova(2))
  await Promise.all([enviarFila(), enviarFila({ forcar: true }), enviarFila()])
  expect(registros.size).toBe(2)
  expect(pedidos).toBe(2)
  servidor.events.removeAllListeners()
})

test.each([500, 503, 429, 404])('%i mantém a foto guardada e espera para repetir', async (status) => {
  servidor.use(http.post(`${API}/captura/registros`, () => problema(status, 'agora não')))
  await guardar(nova())
  await enviarFila()
  const c = await uma()
  expect(c).toMatchObject({ estado: 'guardada', tentativas: 1 })
  expect(c.foto).toBeDefined()
  const pedido = vi.fn()
  servidor.events.on('request:start', pedido)
  await enviarFila()
  expect(pedido).not.toHaveBeenCalled()
  servidor.events.removeAllListeners()
})

test('a espera vale para a fila toda: uma falha não dispara as outras fotos', async () => {
  let pedidos = 0
  servidor.use(
    http.post(`${API}/captura/registros`, () => {
      pedidos += 1
      return problema(429, 'calma', { 'Retry-After': '90' })
    }),
  )
  for (let i = 0; i < 3; i++) await guardar(nova(i))
  expect(await enviarFila()).toBeGreaterThan(Date.now() + 80_000)
  await enviarFila()
  // A volta da rede (página ou service worker) também respeita a espera pedida pelo servidor.
  await enviarFila({ forcar: 'rede' })
  expect(pedidos).toBe(1)
  await enviarFila({ forcar: true })
  expect(pedidos).toBe(2)
})

test('a volta da rede não espera o recuo de uma falha de rede', async () => {
  const { registros } = capturaReal({ perderRespostas: 1 })
  await guardar(nova(1))
  await guardar(nova(2))
  await enviarFila()
  expect(await enviarFila({ forcar: 'rede' })).toBeUndefined()
  expect(registros.size).toBe(2)
})

test('uma foto que sempre falha não prende as outras', async () => {
  servidor.use(
    http.post(`${API}/captura/registros`, async ({ request }) =>
      (await request.formData()).get('capturado_em') === nova(1).capturado_em
        ? problema(500, 'erro')
        : HttpResponse.json({ registro_id: 'r-2' }, { status: 202 }),
    ),
  )
  await guardar(nova(1))
  await guardar(nova(2))
  await enviarFila()
  await enviarFila({ forcar: true })
  expect((await listar()).map((c) => c.estado)).toEqual(['enviada', 'guardada'])
})

test('Retry-After vale quando é maior que o recuo', async () => {
  servidor.use(
    http.post(`${API}/captura/registros`, () => problema(429, 'calma', { 'Retry-After': '90' })),
  )
  await guardar(nova())
  const proxima = await enviarFila()
  expect(proxima).toBeGreaterThan(Date.now() + 80_000)
})

test.each([413, 415, 422])('%i recusa com o motivo do servidor e não para a fila', async (status) => {
  let vez = 0
  servidor.use(
    http.post(`${API}/captura/registros`, () =>
      vez++ === 0
        ? problema(status, 'O registro está fora do município.')
        : HttpResponse.json({ registro_id: 'r-9' }, { status: 202 }),
    ),
  )
  await guardar(nova(1))
  await guardar(nova(2))
  expect(await enviarFila()).toBeUndefined()
  const [segunda, primeira] = await listar()
  expect(primeira).toMatchObject({ estado: 'recusada', motivo: 'O registro está fora do município.' })
  expect(primeira?.foto).toBeDefined()
  expect(segunda).toMatchObject({ estado: 'enviada' })
})

test('413 em HTML, do nginx, também tem motivo', async () => {
  servidor.use(
    http.post(`${API}/captura/registros`, () => new HttpResponse('<html>', { status: 413 })),
  )
  await guardar(nova())
  await enviarFila()
  expect((await uma()).motivo).toBe('A foto é grande demais para ser enviada.')
})

test('401 cria outra sessão uma vez e envia com ela', async () => {
  await (await banco()).put('chaves', sessao('vencido'), 'sessao')
  const tokens: (string | null)[] = []
  servidor.use(
    http.post(`${API}/captura/registros`, ({ request }) => {
      tokens.push(request.headers.get('Authorization'))
      return tokens.length === 1
        ? problema(401, 'Token inválido')
        : HttpResponse.json({ registro_id: 'r-1' }, { status: 202 })
    }),
  )
  await guardar(nova())
  await enviarFila()
  expect(tokens).toEqual(['Bearer vencido', 'Bearer token-1'])
  expect((await uma()).estado).toBe('enviada')
})

test('"enviando" deixado por um app fechado é retomado', async () => {
  const { registros } = capturaReal()
  await guardar(nova())
  await (await banco()).put('capturas', { ...(await uma()), estado: 'enviando' })
  await enviarFila()
  expect(registros.size).toBe(1)
  expect((await uma()).estado).toBe('enviada')
})

test('a fila para em 20 fotos; as enviadas não contam', async () => {
  capturaReal()
  await guardar(nova())
  await enviarFila()
  for (let i = 0; i < FOTOS_MAX; i++) await guardar(nova(i))
  await expect(guardar(nova())).rejects.toBeInstanceOf(FilaCheia)
})

test('descartar só apaga recusadas', async () => {
  const id = await guardar(nova())
  await descartar(id)
  expect(await listar()).toHaveLength(1)
  await (await banco()).put('capturas', { ...(await uma()), estado: 'recusada' })
  await descartar(id)
  expect(await listar()).toHaveLength(0)
})

test('o recuo vai de 2 s a 5 min', () => {
  expect([1, 2, 3].map((n) => espera(n))).toEqual([2000, 4000, 8000])
  expect(espera(50)).toBe(ESPERA_ENVIO_MAX_MS)
})
