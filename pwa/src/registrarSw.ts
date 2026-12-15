import { ETIQUETA_SYNC } from './config'

interface ComSync extends ServiceWorkerRegistration {
  sync?: { register(tag: string): Promise<void> }
}

export function registrarSw(): void {
  if (import.meta.env.PROD && 'serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js').catch(() => undefined)
  }
}

/** Pede o envio em segundo plano. Sem o recurso (Safari), o app envia quando estiver aberto. */
export async function pedirSync(): Promise<void> {
  try {
    const registro = (await navigator.serviceWorker?.getRegistration()) as ComSync | undefined
    await registro?.sync?.register(ETIQUETA_SYNC)
  } catch {
    // Permissão negada ou modo anônimo: valem os gatilhos da página.
  }
}
