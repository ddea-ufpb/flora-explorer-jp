import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'
import { defineConfig } from 'vitest/config'

// Em desenvolvimento, as APIs e as fotos vêm do Compose, pelo mesmo nginx da versão final.
const COMPOSE = process.env.PWA_COMPOSE ?? 'http://127.0.0.1:8080'

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      strategies: 'injectManifest',
      srcDir: 'src',
      filename: 'sw.ts',
      // O registro é nosso (src/registrarSw.ts): nada de recarregar a página no meio de uma captura.
      injectRegister: null,
      injectManifest: { globPatterns: ['**/*.{html,js,css,woff2,svg,png}'] },
      manifest: {
        id: '/',
        name: 'Flora Explorer JP',
        short_name: 'Flora JP',
        description: 'Fotografe uma planta de João Pessoa e descubra a espécie.',
        lang: 'pt-BR',
        start_url: '/',
        scope: '/',
        display: 'standalone',
        orientation: 'portrait',
        background_color: '#f2f6ee',
        theme_color: '#0b4a2f',
        icons: [
          { src: '/icones/192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icones/512.png', sizes: '512x512', type: 'image/png' },
          { src: '/icones/mascara-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
    }),
  ],
  build: { target: 'es2022', sourcemap: false },
  server: { proxy: { '/api': COMPOSE } },
  test: {
    environment: 'jsdom',
    environmentOptions: { jsdom: { url: 'http://127.0.0.1:8080/' } },
    include: ['src/**/*.test.{ts,tsx}'],
    setupFiles: ['src/testes/preparo.ts'],
    restoreMocks: true,
  },
})
