import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { MemoryRouter } from 'react-router'
import { expect, test, vi } from 'vitest'

import type { Celula, EspecieNaCelula } from '../api/cliente'
import { Rotas } from '../App'
import { banco } from '../armazem/banco'
import { AnuncioProvider } from '../componentes/Anuncio'
import { API, problema, servidor, sessao } from '../testes/servidor'

// O desenho do mapa se confere no navegador (e2e/explorar.spec.ts).
const mapa = vi.hoisted(() => ({ quebrado: false }))
vi.mock('../mapa/MapaLeaflet', () => ({
  default: ({ aoSelecionar }: { aoSelecionar: (id: string) => void }) => {
    if (mapa.quebrado) throw new Error('arquivo do mapa não carregou')
    return (
    <button type="button" onClick={() => aoSelecionar('c-1')}>
      tocar c-1
    </button>
    )
  },
}))

function abrir(rota: string) {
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

const IPE = {
  especie_id: 7,
  nome_cientifico: 'Handroanthus impetiginosus',
  nome_popular: 'ipê-roxo',
  familia: 'Bignoniaceae',
  origem: 'nativa',
}
const COSMOS = {
  especie_id: 8,
  nome_cientifico: 'Cosmos sulphureus',
  nome_popular: null,
  familia: null,
  origem: 'exotica',
}
const meu = (extra: object = {}) =>
  http.get(`${API}/catalogo/meu`, () =>
    HttpResponse.json({
      total_especies: 2,
      sem_especie: 3,
      inclui_sinteticos: false,
      especies: [
        { ...IPE, registros: 1, primeira_descoberta_em: '2026-12-15T12:00:00Z', primeiro_registro_id: 'r-1' },
        { ...COSMOS, registros: 4, primeira_descoberta_em: '2026-12-10T12:00:00Z', primeiro_registro_id: 'r-9' },
      ],
      ...extra,
    }),
  )
const cidade = (extra: object = {}) =>
  http.get(`${API}/catalogo/coletivo`, () =>
    HttpResponse.json({
      total_especies: 4,
      por_origem: { nativa: 3, exotica: 1, exotica_invasora: 0 },
      inclui_sinteticos: true,
      especies: [{ ...IPE, registros: 1200, exploradores: 1 }],
      ...extra,
    }),
  )
const comSessao = async () => (await banco()).put('chaves', sessao(), 'sessao')

test('sem nenhum envio, Minhas espécies fica vazia e não cria sessão nem chama a API', async () => {
  abrir('/catalogo')
  expect(await screen.findByRole('heading', { name: 'Nenhuma espécie ainda' })).toBeVisible()
  expect(screen.getByRole('link', { name: 'Fotografar uma planta' })).toBeVisible()
  expect(screen.getByText(/fica neste aparelho até você criar uma conta/)).toBeVisible()
  expect(await (await banco()).get('chaves', 'sessao')).toBeUndefined()
})

test('Minhas espécies: totais, sem nome popular, e a foto só quando está neste aparelho', async () => {
  await comSessao()
  await (await banco()).put('capturas', {
    client_uuid: 'u-1',
    capturado_em: '2026-12-15T12:00:00Z',
    estado: 'enviada',
    tentativas: 0,
    proxima_em: 0,
    registro_id: 'r-1',
    autor_id: sessao().autor_id,
    resumo: { resultado: 'identificado' },
  })
  servidor.use(meu())
  abrir('/catalogo')
  expect(await screen.findByRole('heading', { name: '2 espécies descobertas' })).toBeVisible()
  expect(screen.getByText('3 plantas ainda sem espécie.')).toBeVisible()
  expect(screen.getByText('1 registro, desde 15 de dezembro de 2026')).toBeVisible()
  expect(screen.getByText('Ipê-roxo')).toBeVisible()
  expect(screen.getByText('Cosmos sulphureus')).toHaveAttribute('lang', 'la')
  const fotos = await screen.findAllByRole('link', { name: /Ver minha foto/ })
  expect(fotos).toHaveLength(1)
  expect(fotos[0]).toHaveAttribute('href', '/registros/u-1')
})

test('sessão vencida não parece catálogo vazio', async () => {
  await (await banco()).put('chaves', { ...sessao(), expira_em: '2020-01-01T00:00:00Z' }, 'sessao')
  abrir('/catalogo')
  expect(await screen.findByText(/ao seu catálogo venceu/)).toBeVisible()
  expect(screen.queryByText('Nenhuma espécie ainda')).toBeNull()
})

test('fotos de uma sessão já trocada são avisadas no catálogo novo', async () => {
  await comSessao()
  await (await banco()).put('capturas', {
    client_uuid: 'u-0',
    capturado_em: '2026-11-01T12:00:00Z',
    estado: 'enviada',
    tentativas: 0,
    proxima_em: 0,
    registro_id: 'r-0',
    autor_id: 'outro',
  })
  servidor.use(meu())
  abrir('/catalogo')
  expect(await screen.findByText(/descobertas mais antigas venceu/)).toBeVisible()
})

test('erro não parece lista vazia, e Tentar de novo recupera', async () => {
  await comSessao()
  servidor.use(http.get(`${API}/catalogo/meu`, () => problema(503, 'fora'), { once: true }), meu())
  const pessoa = abrir('/catalogo')
  expect(await screen.findByText('Não conseguimos carregar seu catálogo.')).toBeVisible()
  expect(screen.queryByText('Nenhuma espécie ainda')).toBeNull()
  await pessoa.click(screen.getByRole('button', { name: 'Tentar de novo' }))
  expect(await screen.findByRole('heading', { name: '2 espécies descobertas' })).toBeVisible()
})

test('Todas da cidade: proporção em texto, filtro muda só a lista, invasora escondida', async () => {
  servidor.use(cidade())
  const pessoa = abrir('/catalogo')
  await pessoa.click(screen.getByRole('tab', { name: 'Todas da cidade' }))
  expect(await screen.findByRole('heading', { name: '4 espécies na cidade' })).toBeVisible()
  expect(screen.getByText('3 nativas (75%)')).toBeVisible()
  expect(screen.getByText('1 exótica (25%)')).toBeVisible()
  expect(screen.getByText('1.200 registros de 1 explorador')).toBeVisible()
  expect(screen.getByText('Inclui dados de demonstração.')).toBeVisible()
  expect(screen.queryByRole('radio', { name: 'Invasoras' })).toBeNull()

  await pessoa.click(screen.getByRole('radio', { name: 'Exóticas' }))
  expect(screen.getByText('Nenhuma espécie desse tipo ainda.')).toBeVisible()
  expect(screen.getByRole('heading', { name: '4 espécies na cidade' })).toBeVisible()
  await pessoa.click(screen.getByRole('button', { name: 'Limpar filtro' }))
  expect(screen.getByText('Ipê-roxo')).toBeVisible()
})

test('a seta troca de aba e leva o foco', async () => {
  servidor.use(cidade())
  const pessoa = abrir('/catalogo')
  const minhas = await screen.findByRole('tab', { name: 'Minhas espécies' })
  minhas.focus()
  await pessoa.keyboard('{ArrowRight}')
  expect(screen.getByRole('tab', { name: 'Todas da cidade' })).toHaveFocus()
  expect(screen.getByRole('tab', { name: 'Todas da cidade' })).toHaveAttribute('aria-selected', 'true')
})

const detalhe = (extra: object = {}) =>
  http.get(`${API}/catalogo/especies/:id`, () =>
    HttpResponse.json({
      ...IPE,
      bioma: 'Mata Atlântica',
      registros_meus: 0,
      registros_todos: 1,
      fonte: 'Flora e Funga do Brasil (REFLORA)',
      ...extra,
    }),
  )

test('espécie completa, e o Voltar devolve a aba e o filtro', async () => {
  servidor.use(cidade(), detalhe())
  const pessoa = abrir('/catalogo?aba=cidade&origem=nativa')
  await pessoa.click(await screen.findByRole('link', { name: /Ipê-roxo/ }))
  expect(await screen.findByText('Mata Atlântica')).toBeVisible()
  expect(screen.getByText('Ocorre naturalmente no Brasil.')).toBeVisible()
  expect(screen.getByText('Ainda não encontrada')).toBeVisible()
  expect(screen.getByText('Fonte: Flora e Funga do Brasil (REFLORA)')).toBeVisible()
  await pessoa.click(screen.getByRole('link', { name: 'Voltar' }))
  expect(await screen.findByRole('tab', { name: 'Todas da cidade', selected: true })).toBeVisible()
  expect(screen.getByRole('radio', { name: 'Nativas' })).toBeChecked()
})

test('espécie sem nome popular nem bioma', async () => {
  servidor.use(detalhe({ ...COSMOS, bioma: null }))
  abrir('/especies/8')
  const titulo = await screen.findByRole('heading', { name: 'Cosmos sulphureus' })
  expect(titulo).toHaveAttribute('lang', 'la')
  expect(screen.queryByText('Bioma')).toBeNull()
  expect(screen.queryByText('Família')).toBeNull()
})

test.each(['/especies/99', '/especies/abc', '/especies/0'])('%s: espécie não encontrada', async (rota) => {
  servidor.use(http.get(`${API}/catalogo/especies/:id`, () => problema(404, 'fora')))
  abrir(rota)
  expect(await screen.findByRole('heading', { name: 'Espécie não encontrada' })).toBeVisible()
})

const celula = (id: string, extra: object = {}): Celula => ({
  id,
  geometry: {
    type: 'Polygon',
    coordinates: [
      [
        [-34.883, -7.149],
        [-34.883, -7.147],
        [-34.881, -7.147],
        [-34.881, -7.149],
        [-34.883, -7.149],
      ],
    ],
  },
  properties: {
    celula: id,
    registros: 12,
    especies: 1,
    nativas: 9,
    exoticas: 1,
    invasoras: 0,
    sem_origem: 0,
    sem_especie: 2,
    lista: [{ especie_id: 7, nome_cientifico: IPE.nome_cientifico, origem: 'nativa', registros: 10 }],
    ...extra,
  },
})
const exploradores = (features: Celula[], extra: object = {}) =>
  http.get(`${API}/mapa/celulas`, () =>
    HttpResponse.json({ k_minimo: 3, inclui_sinteticos: false, features, ...extra }),
  )
const gbif = (features: Celula[]) =>
  http.get(`${API}/mapa/referencia`, () =>
    HttpResponse.json({
      atribuicao: { texto: 'GBIF.org, ocorrências CC0 1.0 e CC-BY 4.0', url: 'https://x', consulta_em: '2026-11-19' },
      features,
    }),
  )

test('mapa: tocar numa célula abre o painel, e nada disso cria sessão', async () => {
  servidor.use(exploradores([celula('c-1')]))
  const pessoa = abrir('/mapa')
  await pessoa.click(await screen.findByRole('button', { name: 'tocar c-1' }))
  const painel = screen.getByRole('region', { name: '3,2 km ao sul do Centro' })
  expect(within(painel).getByText('9 registros')).toBeVisible()
  expect(within(painel).getByText('Planta sem espécie (2)')).toBeVisible()
  expect(within(painel).getByRole('link', { name: IPE.nome_cientifico })).toHaveAttribute('href', '/especies/7')
  expect(screen.getByRole('status')).toHaveTextContent('3,2 km ao sul do Centro: 12 registros, 1 espécie.')
  expect(await (await banco()).get('chaves', 'sessao')).toBeUndefined()
})

test('lista: a célula com muitas espécies abre aos poucos, e espécie fora do catálogo não tem link', async () => {
  const lista: EspecieNaCelula[] = Array.from({ length: 1035 }, (_, i) => ({
    especie_id: null,
    nome_cientifico: `Species numero${i}`,
    origem: null,
    registros: 1,
  }))
  servidor.use(exploradores([]), gbif([celula('g-1', { lista, especies: 1035, sem_especie: 0 })]))
  const pessoa = abrir('/mapa?ver=lista&gbif=1')
  expect(await screen.findByText(/Fonte: GBIF.org.*19 de novembro de 2026/)).toBeVisible()
  expect(screen.getByText(/Ainda não há célula com registros de 3 pessoas/)).toBeVisible()
  await pessoa.click(screen.getByRole('button', { name: /3,2 km ao sul do Centro/ }))
  expect(screen.getAllByText(/^Species/)).toHaveLength(20)
  expect(screen.queryByRole('link', { name: /Species/ })).toBeNull()
  await pessoa.click(screen.getByRole('button', { name: 'Mostrar mais espécies (1.015)' }))
  expect(screen.getAllByText(/^Species/)).toHaveLength(40)
})

test('o filtro do mapa vai para a API, e vazio com filtro tem texto próprio', async () => {
  const pedidos: string[] = []
  servidor.use(
    http.get(`${API}/mapa/celulas`, ({ request }) => {
      const { search } = new URL(request.url)
      pedidos.push(search)
      return HttpResponse.json({ k_minimo: 3, inclui_sinteticos: true, features: search ? [] : [celula('c-1')] })
    }),
  )
  const pessoa = abrir('/mapa?ver=lista')
  expect(await screen.findByText('Inclui dados de demonstração.')).toBeVisible()
  await pessoa.click(screen.getByRole('radio', { name: 'Exóticas' }))
  expect(await screen.findByText('Nenhuma célula dos exploradores com exóticas.')).toBeVisible()
  await waitFor(() => expect(pedidos).toContain('?origem=exotica'))
})

test('erro no mapa não parece mapa vazio', async () => {
  servidor.use(http.get(`${API}/mapa/celulas`, () => problema(503, 'fora')))
  abrir('/mapa')
  expect(await screen.findByText('Não conseguimos carregar os registros dos exploradores.')).toBeVisible()
  expect(screen.queryByText(/Ainda não há célula/)).toBeNull()
})

test('mapa que não carrega não derruba a tela: a lista continua', async () => {
  mapa.quebrado = true
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
  servidor.use(exploradores([celula('c-1')]))
  const pessoa = abrir('/mapa')
  expect(await screen.findByText(/Não conseguimos abrir o mapa/)).toBeVisible()
  await pessoa.click(screen.getByRole('radio', { name: 'Lista' }))
  expect(await screen.findByRole('button', { name: /3,2 km ao sul do Centro/ })).toBeVisible()
  mapa.quebrado = false
})

const enviada = (extra: object = {}) => ({
  client_uuid: 'u-1',
  capturado_em: '2026-12-15T12:00:00Z',
  estado: 'enviada' as const,
  tentativas: 0,
  proxima_em: 0,
  registro_id: 'r-1',
  autor_id: sessao().autor_id,
  resumo: { resultado: 'identificado' as const },
  ...extra,
})

test('com fotos de uma sessão vencida, a espécie não diz que a pessoa nunca a encontrou', async () => {
  await (await banco()).put('capturas', enviada({ autor_id: 'outro' }))
  servidor.use(detalhe())
  abrir('/especies/7')
  expect(await screen.findByText(/o acesso a elas venceu/)).toBeVisible()
  expect(screen.queryByText('Ainda não encontrada')).toBeNull()
})

test('catálogo atrasado: pergunta de novo até alcançar, e para no erro', async () => {
  await comSessao()
  await (await banco()).put('capturas', enviada())
  let pedidos = 0
  const vazio = { total_especies: 0, sem_especie: 0, inclui_sinteticos: false, especies: [] }
  servidor.use(
    http.get(`${API}/catalogo/meu`, () => {
      pedidos += 1
      return pedidos === 1 ? HttpResponse.json(vazio) : problema(503, 'fora')
    }),
  )
  abrir('/catalogo')
  expect(await screen.findByText('Não conseguimos atualizar seu catálogo.', {}, { timeout: 5000 })).toBeVisible()
  await new Promise((ok) => setTimeout(ok, 3500))
  expect(pedidos).toBe(2)
}, 12_000)

test('Voltar refaz o caminho inteiro: catálogo, foto, espécie', async () => {
  await comSessao()
  await (await banco()).put('capturas', enviada())
  servidor.use(
    meu(),
    detalhe(),
    http.get(`${API}/captura/registros/r-1`, () =>
      HttpResponse.json({
        registro_id: 'r-1',
        status: 'processado',
        identificacao: { resultado: 'identificado', especie_id: 7, nome_sugerido: 'x', confianca: 0.9 },
        foto_url: null,
      }),
    ),
  )
  const pessoa = abrir('/catalogo?origem=nativa')
  await pessoa.click(await screen.findByRole('link', { name: /Ver minha foto/ }))
  await pessoa.click(await screen.findByRole('link', { name: 'Ver a espécie' }, { timeout: 4000 }))
  expect(await screen.findByText('Mata Atlântica')).toBeVisible()
  await pessoa.click(screen.getByRole('link', { name: 'Voltar' }))
  await screen.findByRole('heading', { name: 'Sua planta' })
  await pessoa.click(screen.getByRole('link', { name: 'Voltar' }))
  expect(await screen.findByRole('heading', { name: 'Meu catálogo' })).toBeVisible()
  expect(await screen.findByRole('radio', { name: 'Nativas' })).toBeChecked()
}, 10_000)
