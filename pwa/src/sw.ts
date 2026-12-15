/// <reference lib="webworker" />
// Guarda só os arquivos do app. Nenhuma resposta de /api nem foto entra em cache.
import { createHandlerBoundToURL, precacheAndRoute } from 'workbox-precaching'
import { NavigationRoute, registerRoute } from 'workbox-routing'

import { ETIQUETA_SYNC } from './config'
import { enviarFila } from './fila/fila'

declare const self: ServiceWorkerGlobalScope & { __WB_MANIFEST: { url: string; revision: string }[] }

interface SyncEvent extends ExtendableEvent {
  readonly tag: string
}

precacheAndRoute(self.__WB_MANIFEST)
registerRoute(
  new NavigationRoute(createHandlerBoundToURL('/index.html'), { denylist: [/^\/api\//, /^\/saude$/, /X-Amz-/] }),
)

self.addEventListener('install', () => void self.skipWaiting())
self.addEventListener('activate', (evento) => evento.waitUntil(self.clients.claim()))

// Background Sync (Chrome Android): o navegador acorda o worker quando a rede volta, mesmo com o app
// fechado. Rejeitar a promessa pede ao navegador outra tentativa mais tarde.
self.addEventListener('sync' as 'message', (evento: unknown) => {
  const sync = evento as SyncEvent
  if (sync.tag !== ETIQUETA_SYNC) return
  sync.waitUntil(
    enviarFila({ forcar: 'rede' }).then((proxima) => {
      if (proxima !== undefined) throw new Error('ainda há fotos na fila')
    }),
  )
})
