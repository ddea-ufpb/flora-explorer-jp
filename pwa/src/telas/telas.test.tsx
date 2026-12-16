import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'

import { Rotas } from '../App'
import { banco, type Captura } from '../armazem/banco'
import { avisoAceito } from '../aviso'
import { AnuncioProvider } from '../componentes/Anuncio'
import { API, problema, servidor, sessao } from '../testes/servidor'

function abrir(rota = '/') {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <AnuncioProvider>
        <MemoryRouter initialEntries={[rota]}>
          <Rotas />
        </MemoryRouter>
      </AnuncioProvider>
    </QueryClientProvider>,
  )
  return userEvent.setup()
}

const ID = '11111111-1111-4111-8111-111111111111'
async function comEnviada(extra: Partial<Captura> = {}) {
  const db = await banco()
  await db.put('chaves', sessao(), 'sessao')
  await db.put('capturas', {
    client_uuid: ID,
    capturado_em: '2026-12-15T12:00:00.000Z',
    estado: 'enviada',
    tentativas: 0,
    proxima_em: 0,
    registro_id: 'r-1',
    resumo: { resultado: 'pendente' },
    ...extra,
  })
}

const registro = (extra: object = {}) =>
  http.get(`${API}/captura/registros/r-1`, () =>
    HttpResponse.json({
      registro_id: 'r-1',
      status: 'processado',
      celula_publica: '31985:1:1',
      capturado_em: '2026-12-15T12:00:00Z',
      identificacao: {
        resultado: 'identificado',
        especie_id: 7,
        nome_sugerido: 'Handroanthus impetiginosus',
        confianca: 0.93,
      },
      foto_url: 'http://127.0.0.1:8080/flora-fotos/registros/r-1.jpg?X-Amz-Signature=a',
      ...extra,
    }),
  )

const getUserMedia = vi.fn()
beforeEach(() => {
  getUserMedia.mockReset()
  Object.defineProperty(navigator, 'mediaDevices', { value: { getUserMedia }, configurable: true })
})
afterEach(() => vi.restoreAllMocks())

test('sem aceite, Fotografar leva ao aviso, e "Agora não" não grava nem abre a câmera', async () => {
  const pessoa = abrir()
  await pessoa.click(await screen.findByRole('link', { name: 'Fotografar uma planta' }))
  expect(await screen.findByText(/sua foto é enviada ao Pl@ntNet/)).toBeVisible()
  await pessoa.click(screen.getByRole('button', { name: 'Agora não' }))
  expect(await screen.findByRole('heading', { name: 'Flora Explorer JP' })).toBeVisible()
  expect(avisoAceito()).toBe(false)
  expect(localStorage).toHaveLength(0)
  expect(getUserMedia).not.toHaveBeenCalled()
})

test('"Aceito" guarda versão e data; outra versão do texto pede de novo', async () => {
  getUserMedia.mockRejectedValue(new DOMException('x', 'NotAllowedError'))
  const pessoa = abrir('/aviso')
  await pessoa.click(screen.getByRole('button', { name: 'Aceito' }))
  const guardado: unknown = JSON.parse(localStorage.getItem('flora-aviso') ?? '')
  expect(guardado).toEqual({
    versao_texto: '2026-12-1',
    aceito_em: expect.stringMatching(/^\d{4}-.*Z$/) as string,
  })
  expect(avisoAceito()).toBe(true)
  localStorage.setItem('flora-aviso', JSON.stringify({ versao_texto: 'antiga' }))
  expect(avisoAceito()).toBe(false)
})

test('câmera negada explica o que fazer, sem oferecer galeria', async () => {
  localStorage.setItem('flora-aviso', JSON.stringify({ versao_texto: '2026-12-1' }))
  getUserMedia.mockRejectedValue(new DOMException('x', 'NotAllowedError'))
  abrir('/camera')
  expect(await screen.findByText(/sem acesso à câmera/)).toBeVisible()
  expect(screen.getByRole('button', { name: 'Tirar foto' })).toBeDisabled()
  expect(document.querySelector('input[type=file]')).toBeNull()
})

test('identificado: nomes, origem com rótulo, confiança em texto e anúncio', async () => {
  await comEnviada()
  servidor.use(
    registro(),
    http.get(`${API}/catalogo/especies/7`, () =>
      HttpResponse.json({
        especie_id: 7,
        nome_cientifico: 'Handroanthus impetiginosus',
        nome_popular: 'ipê-roxo',
        familia: 'Bignoniaceae',
        origem: 'nativa',
      }),
    ),
  )
  abrir(`/registros/${ID}`)
  expect(await screen.findByRole('heading', { name: 'Ipê-roxo' }, { timeout: 3000 })).toBeVisible()
  expect(screen.getByText('Handroanthus impetiginosus')).toHaveAttribute('lang', 'la')
  expect(screen.getByText('Nativa')).toBeVisible()
  expect(screen.getByText('Alta')).toBeVisible()
  expect(screen.getByRole('img', { name: 'Sua foto de ipê-roxo' })).toBeVisible()
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Identificada: ipê-roxo.'))
})

test('sem o catálogo, mostra o nome que veio na identificação', async () => {
  await comEnviada()
  servidor.use(registro(), http.get(`${API}/catalogo/especies/7`, () => problema(503, 'fora')))
  abrir(`/registros/${ID}`)
  expect(
    await screen.findByRole('heading', { name: 'Handroanthus impetiginosus' }, { timeout: 3000 }),
  ).toHaveAttribute('lang', 'la')
})

test.each([
  [{ status: 'processado', identificacao: { resultado: 'nao_identificado', especie_id: null, nome_sugerido: null, confianca: 0.3 } }, 'Não temos certeza'],
  [{ status: 'rejeitado', identificacao: null }, 'Não conseguimos analisar esta foto'],
])('final sem espécie tem mensagem própria (%#)', async (extra, titulo) => {
  await comEnviada()
  servidor.use(registro(extra))
  abrir(`/registros/${ID}`)
  expect(await screen.findByRole('heading', { name: titulo }, { timeout: 3000 })).toBeVisible()
  expect(screen.getByRole('link', { name: 'Fotografar outra' })).toBeVisible()
})

test('apagar pede confirmação, chama o DELETE e tira da lista', async () => {
  await comEnviada({ resumo: { resultado: 'rejeitado' } })
  const apagado = vi.fn()
  servidor.use(
    registro({ status: 'rejeitado', identificacao: null }),
    http.delete(`${API}/captura/registros/r-1`, () => {
      apagado()
      return new HttpResponse(null, { status: 204 })
    }),
  )
  const pessoa = abrir(`/registros/${ID}`)
  await pessoa.click(await screen.findByRole('button', { name: 'Apagar registro' }))
  expect(apagado).not.toHaveBeenCalled()
  await pessoa.click(screen.getByRole('button', { name: 'Apagar registro' }))
  expect(await screen.findByText('Que planta é essa?')).toBeVisible()
  expect(apagado).toHaveBeenCalledOnce()
  expect(await (await banco()).getAll('capturas')).toHaveLength(0)
})

test.each([
  ['vencida', { expira_em: '2020-01-01T00:00:00Z' }],
  ['de outro autor', { autor_id: 'outro' }],
])('sessão %s não apaga o resultado guardado nem diz que o registro sumiu', async (_, mudanca) => {
  await comEnviada({
    autor_id: sessao().autor_id,
    resumo: { resultado: 'identificado', nome_popular: 'ipê-roxo', nome_cientifico: 'H. i.' },
  })
  await (await banco()).put('chaves', { ...sessao(), ...mudanca }, 'sessao')
  abrir(`/registros/${ID}`)
  expect(await screen.findByText(/venceu, depois de 30 dias/)).toBeVisible()
  expect(screen.getByRole('heading', { name: 'Ipê-roxo' })).toBeVisible()
  expect(screen.queryByRole('button', { name: /Apagar|Tirar/ })).toBeNull()
  expect((await (await banco()).get('capturas', ID))?.resumo?.nome_popular).toBe('ipê-roxo')
})

test('a foto não é trocada a cada consulta', async () => {
  await comEnviada()
  let consultas = 0
  servidor.use(
    http.get(`${API}/captura/registros/r-1`, () => {
      consultas += 1
      return HttpResponse.json({
        registro_id: 'r-1',
        status: 'processando',
        identificacao: null,
        foto_url: `http://127.0.0.1:8080/foto.jpg?X-Amz-Signature=${consultas}`,
      })
    }),
  )
  abrir(`/registros/${ID}`)
  await waitFor(() => expect(consultas).toBeGreaterThanOrEqual(2), { timeout: 5000 })
  expect(screen.getByRole('img')).toHaveAttribute('src', expect.stringMatching(/Signature=1$/))
})

test('a lista aberta mostra o resultado quando ele fica pronto', async () => {
  await comEnviada()
  let pronta = false
  servidor.use(
    http.get(`${API}/captura/registros/r-1`, () =>
      HttpResponse.json({
        registro_id: 'r-1',
        status: pronta ? 'processado' : 'processando',
        identificacao: pronta ? { resultado: 'nao_identificado' } : null,
        foto_url: null,
      }),
    ),
  )
  abrir()
  expect(await screen.findByText('Enviada, identificando')).toBeVisible()
  pronta = true
  expect(await screen.findByText('Planta sem espécie', {}, { timeout: 8000 })).toBeVisible()
}, 12_000)

test('falha ao apagar não tira da lista', async () => {
  await comEnviada({ resumo: { resultado: 'rejeitado' } })
  servidor.use(
    registro({ status: 'rejeitado', identificacao: null }),
    http.delete(`${API}/captura/registros/r-1`, () => problema(503, 'fora')),
  )
  const pessoa = abrir(`/registros/${ID}`)
  await pessoa.click(await screen.findByRole('button', { name: 'Apagar registro' }))
  await pessoa.click(screen.getByRole('button', { name: 'Apagar registro' }))
  expect(await screen.findByText(/Não foi possível apagar agora/)).toBeVisible()
  expect(await (await banco()).getAll('capturas')).toHaveLength(1)
})
