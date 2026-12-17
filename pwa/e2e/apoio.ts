import AxeBuilder from '@axe-core/playwright'
import { test as base, expect, type Page } from '@playwright/test'

export const TILE = /^https:\/\/tile\.openstreetmap\.org\/\d+\/\d+\/\d+\.png$/
// Cinza de 1 × 1: o OpenStreetMap nunca é chamado pelos testes.
const CINZA = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGM4AQAAygDJmcpdfgAAAABJRU5ErkJggg==',
  'base64',
)

/** Em todo teste, nada sai para a internet: os tiles são respondidos aqui, e o resto é barrado. */
export const test = base.extend<{ pedidosFora: string[] }>({
  pedidosFora: [
    async ({ context, baseURL }, usar) => {
      const fora: string[] = []
      await context.route(
        (url) => /^https?:$/.test(url.protocol) && url.origin !== new URL(baseURL ?? '').origin,
        (rota) => {
          fora.push(rota.request().url())
          return rota.abort()
        },
      )
      await context.route(TILE, (rota) => rota.fulfill({ contentType: 'image/png', body: CINZA }))
      await usar(fora)
      expect(fora, 'pedidos para fora do app').toEqual([])
    },
    { auto: true },
  ],
})

const WCAG = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22a', 'wcag22aa']
const TOQUE_MIN = 48

/** axe-core sem violação A/AA e controles de 48 × 48 px (o crédito do mapa é link em texto). Com CAPTURAS=<pasta>, guarda a imagem. */
export async function conferirTela(page: Page, nome: string) {
  const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze()
  expect(
    violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`),
    `axe em "${nome}"`,
  ).toEqual([])

  for (const controle of await page.locator('button:visible, a:visible:not(.leaflet-control-attribution a)').all()) {
    const caixa = await controle.boundingBox()
    const rotulo = `${nome}: ${(await controle.textContent()) || (await controle.getAttribute('aria-label'))}`
    expect(caixa?.height, rotulo).toBeGreaterThanOrEqual(TOQUE_MIN)
    expect(caixa?.width, rotulo).toBeGreaterThanOrEqual(TOQUE_MIN)
  }
  // O controle com foco não pode ficar atrás da barra fixa (WCAG 2.4.11).
  const encoberto = await page.evaluate(() => {
    const foco = document.activeElement
    const barra = document.querySelector('.rodape')
    if (!foco || !barra || foco === document.body || barra.contains(foco)) return false
    // O mapa é mais alto que o espaço livre: basta não ficar escondido por inteiro.
    const caixa = foco.getBoundingClientRect()
    const ponta = foco.classList.contains('mapa') ? caixa.top : caixa.bottom
    return ponta > barra.getBoundingClientRect().top
  })
  expect(encoberto, `foco encoberto em "${nome}"`).toBe(false)
  const sobra = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(sobra, `rolagem horizontal em "${nome}"`).toBeLessThanOrEqual(0)
  if (process.env.CAPTURAS) await page.screenshot({ path: `${process.env.CAPTURAS}/${nome}.png` })
}

/** O app está instalado quando o service worker controla a página: daí em diante abre sem rede. */
export async function esperarServiceWorker(page: Page) {
  await page.waitForFunction(() => navigator.serviceWorker.controller !== null)
}

export async function aceitarAviso(page: Page) {
  await page.goto('/')
  await page.getByRole('link', { name: 'Fotografar uma planta' }).click()
  await page.getByRole('button', { name: 'Aceito' }).click()
  await expect(page.getByRole('button', { name: 'Tirar foto' })).toBeEnabled()
}

/** Os três toques: disparar, usar, confirmar. */
export async function fotografar(page: Page) {
  await page.getByRole('button', { name: 'Tirar foto' }).click()
  await page.getByRole('button', { name: 'Usar esta foto' }).click()
  await page.getByRole('button', { name: 'Confirmar e guardar' }).click()
  await page.waitForURL(/\/registros\//)
}

/** Estado da fila lido direto do IndexedDB, de qualquer página da mesma origem. */
export function lerFila(page: Page) {
  return page.evaluate(
    () =>
      new Promise<Record<string, unknown>[]>((ok, erro) => {
        const pedido = indexedDB.open('flora')
        pedido.onerror = () => erro(pedido.error)
        pedido.onsuccess = () => {
          const todas = pedido.result.transaction('capturas').objectStore('capturas').getAll()
          todas.onerror = () => erro(todas.error)
          todas.onsuccess = () => {
            pedido.result.close()
            ok(todas.result as Record<string, unknown>[])
          }
        }
      }),
  )
}

/** Bytes da primeira foto guardada na fila. */
export function lerFoto(page: Page) {
  return page.evaluate(
    () =>
      new Promise<number[]>((ok, erro) => {
        const pedido = indexedDB.open('flora')
        pedido.onerror = () => erro(pedido.error)
        pedido.onsuccess = () => {
          const todas = pedido.result.transaction('capturas').objectStore('capturas').getAll()
          todas.onerror = () => erro(todas.error)
          todas.onsuccess = () => {
            pedido.result.close()
            const [primeira] = todas.result as { foto: ArrayBuffer }[]
            ok(primeira ? [...new Uint8Array(primeira.foto)] : [])
          }
        }
      }),
  )
}
