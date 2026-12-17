import { expect } from '@playwright/test'

import { aceitarAviso, conferirTela, esperarServiceWorker, fotografar, test, TILE } from './apoio'

// Precisa da carga da demo (infra/demo/carga.py): células com 3 ou mais autores.

test('da foto ao mapa, pelas 7 telas', async ({ page, pedidosFora }) => {
  await aceitarAviso(page)
  await fotografar(page)
  await page.getByRole('link', { name: 'Ver a espécie' }).click({ timeout: 45_000 })
  await expect(page.getByText('Fonte: Flora e Funga do Brasil (REFLORA)')).toBeVisible()
  await conferirTela(page, '20-especie')
  await page.getByRole('link', { name: 'Voltar' }).click()
  await page.getByRole('link', { name: 'Voltar' }).click()

  await page.getByRole('link', { name: 'Catálogo' }).click()
  await expect(page.getByRole('heading', { name: '1 espécie descoberta' })).toBeVisible()
  await conferirTela(page, '21-minhas')
  await page.getByRole('link', { name: /Ver minha foto/ }).click()
  await expect(page.getByRole('img', { name: /^Sua foto de/ })).toBeVisible()
  await page.getByRole('link', { name: 'Voltar' }).click()

  await page.getByRole('tab', { name: 'Todas da cidade' }).click()
  await expect(page.getByText('Inclui dados de demonstração.')).toBeVisible()
  await conferirTela(page, '22-cidade')

  await page.getByRole('link', { name: 'Mapa' }).click()
  await expect(page.locator('.mapa .celula.exploradores').first()).toBeVisible()
  await expect(page.locator('.leaflet-tile-loaded').first()).toBeVisible()
  await conferirTela(page, '23-mapa')

  // Toque a 15 px do círculo: a célula é pequena demais para exigir pontaria.
  const alvo = await page.locator('.mapa .celula.exploradores').last().boundingBox()
  if (!alvo) throw new Error('célula sem posição')
  await page.touchscreen.tap(alvo.x + alvo.width / 2 + 4, alvo.y + alvo.height / 2 + 4)
  await expect(page.getByRole('region', { name: /Centro$/ })).toBeVisible()
  await conferirTela(page, '24-celula')
  expect(pedidosFora).toEqual([])
})

test('só o OpenStreetMap recebe o Referer, e só a origem; nenhum tile fica guardado', async ({
  page,
  baseURL,
}) => {
  const violacoes: string[] = []
  page.on('console', (m) => {
    if (/Content Security Policy/i.test(m.text())) violacoes.push(m.text())
  })
  await page.goto('/')
  await esperarServiceWorker(page)
  const tile = page.waitForRequest(TILE)
  const api = page.waitForRequest(/\/api\/mapa\/celulas/)
  await page.goto('/mapa?origem=nativa')
  expect(await (await tile).headerValue('referer')).toBe(`${baseURL}/`)
  expect(await (await api).headerValue('referer')).toBeNull()
  await expect(page.locator('.leaflet-tile-loaded').first()).toBeVisible()
  await expect(page.getByRole('link', { name: 'OpenStreetMap' })).toBeVisible()
  const guardados = await page.evaluate(async () => {
    const urls: string[] = []
    for (const nome of await caches.keys()) {
      for (const pedido of await (await caches.open(nome)).keys()) urls.push(pedido.url)
    }
    return urls
  })
  expect(guardados.length).toBeGreaterThan(0)
  expect(guardados.filter((u) => /openstreetmap|\/api\//.test(u))).toEqual([])
  expect(violacoes).toEqual([])
})

test('camada do GBIF, quadrado ao aproximar e lista pelo teclado', async ({ page }) => {
  await page.goto('/mapa')
  await expect(page.locator('.mapa .celula.exploradores').first()).toBeVisible()
  await expect(page.locator('.mapa .celula.gbif')).toHaveCount(0)
  const gbif = page.getByRole('checkbox', { name: /Mostrar registros do GBIF/ })
  await gbif.click()
  await expect(gbif).toBeChecked()
  await expect(page.getByText(/Fonte: GBIF.org/)).toBeVisible()
  await expect(page.locator('.mapa .celula.gbif')).not.toHaveCount(0)
  await conferirTela(page, '25-gbif')

  // Da alternância, que vem antes do mapa, à lista, sem mouse.
  await page.getByRole('radio', { name: 'Mapa' }).focus()
  await page.keyboard.press('ArrowRight')
  await expect(page.getByRole('radio', { name: 'Lista' })).toBeChecked()
  const maior = page.getByRole('region', { name: 'GBIF' }).getByRole('button').first()
  await maior.focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('button', { name: /Mostrar mais espécies/ })).toBeVisible()
  await conferirTela(page, '26-lista')

  await page.getByRole('button', { name: 'Ver no mapa' }).first().click()
  // A mesma célula pode estar nas duas camadas.
  const selecionada = page.locator('.mapa .celula.selecionada').first()
  await expect(selecionada).toBeVisible()
  await page.getByRole('button', { name: 'Aproximar' }).click()
  // No zoom 15 ou mais, o caminho da célula é um quadrado (quatro lados), não um círculo (arcos).
  await expect(selecionada).not.toHaveAttribute('d', /a/)
  const [mapa, quadrado] = await Promise.all([
    page.locator('.mapa').boundingBox(),
    selecionada.boundingBox(),
  ])
  if (!mapa || !quadrado) throw new Error('célula sem posição')
  const meio = (c: typeof mapa) => ({ x: c.x + c.width / 2, y: c.y + c.height / 2 })
  expect(Math.abs(meio(quadrado).x - meio(mapa).x)).toBeLessThan(30)
  expect(Math.abs(meio(quadrado).y - meio(mapa).y)).toBeLessThan(30)
  await conferirTela(page, '27-quadrado')

  // Mais de perto, o toque vale no quadrado inteiro, longe do centro dele.
  await page.getByRole('button', { name: 'Aproximar' }).click()
  await page.waitForTimeout(400)
  await page.getByRole('button', { name: 'Aproximar' }).click()
  await page.waitForTimeout(400)
  await page.locator('.mapa').scrollIntoViewIfNeeded()
  const grande = await selecionada.boundingBox()
  if (!grande) throw new Error('célula sem posição')
  expect(grande.width).toBeGreaterThan(180)
  const painel = page.getByRole('region', { name: /Centro$/ })
  const titulo = await painel.getByRole('heading').first().textContent()
  await page.touchscreen.tap(grande.x + 20, grande.y + grande.height - 20)
  await expect(painel.getByRole('heading').first()).toHaveText(titulo ?? '')
  await expect(selecionada).toBeVisible()
})

test('sem o fundo do mapa, as células e a lista continuam', async ({ page, context }) => {
  await context.unroute(TILE)
  await context.route(TILE, (rota) => rota.abort())
  await page.goto('/mapa')
  await expect(page.locator('.mapa .celula.exploradores').first()).toBeVisible()
  await page.locator('label').filter({ hasText: /^Lista$/ }).click()
  await expect(page.getByRole('heading', { name: /^Exploradores: \d+ lugares$/ })).toBeVisible()
})

test('erro e sem conexão têm texto próprio', async ({ page, context }) => {
  await page.goto('/')
  await esperarServiceWorker(page)
  await context.route(/\/api\/mapa\/celulas/, (rota) => rota.fulfill({ status: 503 }))
  await page.goto('/mapa')
  await expect(page.getByRole('alert')).toContainText('Não conseguimos carregar')
  await conferirTela(page, '28-mapa-erro')
  await context.setOffline(true)
  await page.getByRole('link', { name: 'Catálogo' }).click()
  await page.getByRole('tab', { name: 'Todas da cidade' }).click()
  await expect(page.getByText('Sem conexão. Conecte-se para ver o catálogo da cidade.')).toBeVisible()
  await conferirTela(page, '29-cidade-sem-rede')
})
