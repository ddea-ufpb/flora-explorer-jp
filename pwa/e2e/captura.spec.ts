import { expect, test } from '@playwright/test'

import { aceitarAviso, conferirTela, esperarServiceWorker, fotografar, lerFila, lerFoto } from './apoio'

// Cenário "alta" do plantnet-falso.
const CIENTIFICO = 'Opuntia dillenii'

test('da câmera à espécie, com a foto, e apagar', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Que planta é essa?' })).toBeVisible()
  await conferirTela(page, '01-inicio')

  await page.getByRole('link', { name: 'Fotografar uma planta' }).click()
  await expect(page.getByText(/sua foto é enviada ao Pl@ntNet/)).toBeVisible()
  await conferirTela(page, '02-aviso')

  await page.getByRole('button', { name: 'Aceito' }).click()
  const disparo = page.getByRole('button', { name: 'Tirar foto' })
  await expect(disparo).toBeEnabled()
  await conferirTela(page, '03-camera')

  await disparo.click()
  await expect(page.getByRole('img', { name: 'Foto que você acabou de tirar' })).toBeVisible()
  await conferirTela(page, '04-foto')

  await page.getByRole('button', { name: 'Usar esta foto' }).click()
  await expect(page.getByText('±12 m')).toBeVisible()
  await conferirTela(page, '05-confirmar')

  await page.getByRole('button', { name: 'Confirmar e guardar' }).click()
  await expect(page.getByRole('heading', { name: 'Identificando…' })).toBeVisible()
  await conferirTela(page, '06-identificando')

  await expect(page.getByText(CIENTIFICO)).toBeVisible({ timeout: 45_000 })
  await expect(page.getByText(CIENTIFICO)).toHaveAttribute('lang', 'la')
  await expect(page.getByRole('status')).toHaveText(/^Identificada: /)
  // A foto vem do S3 pelo nginx, com a assinatura conferida.
  const foto = page.getByRole('img', { name: /^Sua foto de/ })
  await expect.poll(() => foto.evaluate((i: HTMLImageElement) => i.naturalWidth)).toBeGreaterThan(0)
  await conferirTela(page, '07-resultado')

  const [item] = await lerFila(page)
  expect(item).toMatchObject({ estado: 'enviada' })
  for (const campo of ['foto', 'latitude', 'longitude', 'precisao_m']) expect(item).not.toHaveProperty(campo)

  await page.getByRole('link', { name: 'Voltar' }).click()
  await expect(page.getByText('Identificada', { exact: true })).toBeVisible()
  await conferirTela(page, '08-envios')

  await page.getByRole('listitem').getByRole('link').click()
  await page.getByRole('button', { name: 'Apagar registro' }).click()
  await conferirTela(page, '09-apagar')
  await page.getByRole('button', { name: 'Apagar registro' }).click()
  await expect(page.getByRole('heading', { name: 'Que planta é essa?' })).toBeVisible()
})

test('a foto guardada é JPEG sem EXIF, dentro do limite de tamanho', async ({ page, context }) => {
  await aceitarAviso(page)
  await context.setOffline(true)
  await fotografar(page)
  const foto = Buffer.from(await lerFoto(page))
  expect(foto.subarray(0, 3)).toEqual(Buffer.from([0xff, 0xd8, 0xff]))
  expect(foto.includes('Exif\0\0')).toBe(false)
  expect(foto.length).toBeLessThanOrEqual(3 * 1024 * 1024)
})

test('sem rede guarda, abre de novo e envia sozinho quando a rede volta', async ({ page, context }) => {
  await aceitarAviso(page)
  await esperarServiceWorker(page)
  await context.setOffline(true)

  await fotografar(page)
  await expect(page.getByRole('heading', { name: 'Guardada no aparelho' })).toBeVisible()
  await conferirTela(page, '10-guardada-sem-rede')
  await page.getByRole('link', { name: 'Fotografar outra' }).click()
  await fotografar(page)

  // Fecha e abre o app ainda sem rede.
  await page.close()
  const outra = await context.newPage()
  await outra.goto('/')
  await expect(outra.getByText('Guardada no aparelho')).toHaveCount(2)
  await expect(outra.getByText(/Enviada/)).toHaveCount(0)
  await conferirTela(outra, '11-envios-sem-rede')

  await context.setOffline(false)
  await expect
    .poll(async () => (await lerFila(outra)).map((c) => c.estado), { timeout: 30_000 })
    .toEqual(['enviada', 'enviada'])
  await expect(outra.getByText('Guardada no aparelho')).toHaveCount(0)
})

test('Background Sync envia com o app fechado', async ({ page, context, baseURL }) => {
  await aceitarAviso(page)
  await esperarServiceWorker(page)
  await context.setOffline(true)
  await fotografar(page)
  await expect(page.getByRole('heading', { name: 'Guardada no aparelho' })).toBeVisible()

  // /saude é da mesma origem, mas não carrega o app: só o service worker pode enviar.
  await page.goto('about:blank')
  await context.setOffline(false)
  await page.goto('/saude')
  await expect(page.locator('#raiz')).toHaveCount(0)
  expect((await lerFila(page)).map((c) => c.estado)).toEqual(['guardada'])

  // A falta de rede do Playwright é simulada por página, e o Chromium não vê a rede "voltar". O evento
  // vai pelo DevTools: prova o nosso tratamento; o despertar do navegador fica sem teste aqui.
  const cdp = await context.newCDPSession(page)
  const registro = new Promise<string>((ok) => {
    cdp.on('ServiceWorker.workerRegistrationUpdated', ({ registrations }) => {
      const meu = registrations.find((r) => baseURL && r.scopeURL.startsWith(baseURL))
      if (meu) ok(meu.registrationId)
    })
  })
  await cdp.send('ServiceWorker.enable')
  await cdp.send('ServiceWorker.dispatchSyncEvent', {
    origin: baseURL ?? '',
    registrationId: await registro,
    tag: 'enviar-fila',
    lastChance: false,
  })
  await expect
    .poll(async () => (await lerFila(page)).map((c) => c.estado), { timeout: 30_000 })
    .toEqual(['enviada'])
})

test.describe('fora de João Pessoa', () => {
  test.use({ geolocation: { latitude: -8.0476, longitude: -34.877, accuracy: 10 } })

  test('mostra o motivo do servidor e deixa descartar', async ({ page }) => {
    await aceitarAviso(page)
    await fotografar(page)
    await expect(page.getByRole('heading', { name: 'Foto recusada' })).toBeVisible()
    await expect(page.getByText(/fora do município de João Pessoa/)).toBeVisible()
    await conferirTela(page, '12-recusada')
    await page.getByRole('button', { name: 'Descartar foto' }).click()
    await page.getByRole('button', { name: 'Descartar foto' }).click()
    await expect(page.getByRole('heading', { name: 'Que planta é essa?' })).toBeVisible()
    expect(await lerFila(page)).toEqual([])
  })
})

test.describe('GPS ruim', () => {
  test.use({ geolocation: { latitude: -7.137, longitude: -34.846, accuracy: 180 } })

  test('acima de 100 m não confirma; entre 51 e 100 m avisa', async ({ page, context }) => {
    await aceitarAviso(page)
    await page.getByRole('button', { name: 'Tirar foto' }).click()
    await page.getByRole('button', { name: 'Usar esta foto' }).click()
    await expect(page.getByText(/Aguardando um sinal melhor/)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Confirmar e guardar' })).toBeDisabled()
    await conferirTela(page, '13-gps-ruim')
    await context.setGeolocation({ latitude: -7.137, longitude: -34.846, accuracy: 70 })
    await expect(page.getByText(/Posição aproximada/)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Confirmar e guardar' })).toBeEnabled()
    await conferirTela(page, '14-gps-aproximado')
  })
})

test.describe('sem permissão', () => {
  test.use({ permissions: [] })
  test('câmera negada explica e não oferece galeria', async ({ page }) => {
    await page.goto('/aviso')
    await page.getByRole('button', { name: 'Aceito' }).click()
    await expect(page.getByText(/sem acesso à câmera/)).toBeVisible()
    await expect(page.locator('input[type=file]')).toHaveCount(0)
    await conferirTela(page, '15-camera-negada')
  })

  test.describe('só a localização', () => {
    test.use({ permissions: ['camera'] })
    test('localização negada explica e não deixa confirmar', async ({ page }) => {
      await aceitarAviso(page)
      await page.getByRole('button', { name: 'Tirar foto' }).click()
      await page.getByRole('button', { name: 'Usar esta foto' }).click()
      await expect(page.getByText(/sem acesso à localização/)).toBeVisible()
      await expect(page.getByRole('button', { name: 'Confirmar e guardar' })).toBeDisabled()
      await conferirTela(page, '16-local-negado')
    })
  })
})

test('o fluxo inteiro funciona só com o teclado', async ({ page }) => {
  const acionar = async (papel: 'link' | 'button', nome: string) => {
    const alvo = page.getByRole(papel, { name: nome })
    await expect(alvo).toBeEnabled()
    for (let i = 0; i < 12; i++) {
      if (await alvo.evaluate((e) => e === document.activeElement)) break
      await page.keyboard.press('Tab')
    }
    await expect(alvo).toBeFocused()
    await page.keyboard.press('Enter')
  }
  await page.goto('/')
  await acionar('link', 'Fotografar uma planta')
  await acionar('button', 'Aceito')
  await acionar('button', 'Tirar foto')
  await acionar('button', 'Usar esta foto')
  await acionar('button', 'Confirmar e guardar')
  await expect(page.getByText(CIENTIFICO)).toBeVisible({ timeout: 45_000 })
})
