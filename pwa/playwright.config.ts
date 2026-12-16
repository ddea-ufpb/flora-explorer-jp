import { defineConfig, devices } from '@playwright/test'

// Contra o Compose de pé (infra/e2e/subir.sh), pelo nginx da PWA.
const porta = process.env.PORTA_PWA ?? '8080'

export default defineConfig({
  testDir: 'e2e',
  workers: 1,
  timeout: 90_000,
  expect: { timeout: 15_000 },
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    ...devices['Desktop Chrome'],
    baseURL: process.env.PWA_URL ?? `http://127.0.0.1:${porta}`,
    viewport: { width: 360, height: 800 },
    hasTouch: true,
    locale: 'pt-BR',
    timezoneId: 'America/Fortaleza',
    // Longe do ponto do infra/e2e/fluxo.py, que conta os autores da célula dele no mapa.
    geolocation: { latitude: -7.137, longitude: -34.846, accuracy: 12 },
    permissions: ['camera', 'geolocation'],
    // O Chromium completo: o headless-shell não tem a tela de permissão, e a câmera sempre falha nele.
    channel: 'chromium',
    launchOptions: { args: ['--use-fake-device-for-media-stream'] },
    // Só há dados falsos no stack de teste: imagem sintética, ponto fixo e sessão descartável.
    trace: 'retain-on-failure',
  },
})
