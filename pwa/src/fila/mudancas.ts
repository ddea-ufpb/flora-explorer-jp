// Aviso de que a fila mudou, entre a página, outras abas e o service worker.
const CANAL = 'flora-fila'
const locais = new Set<() => void>()
let canal: BroadcastChannel | undefined

function abrir(): BroadcastChannel {
  if (!canal) {
    canal = new BroadcastChannel(CANAL)
    canal.onmessage = () => locais.forEach((f) => f())
  }
  return canal
}

export function avisarMudanca(): void {
  abrir().postMessage(null)
  locais.forEach((f) => f())
}

export function aoMudar(f: () => void): () => void {
  abrir()
  locais.add(f)
  return () => locais.delete(f)
}
