// Aviso de envio ao Pl@ntNet (QUESTIONARIO 2.4). O aceite fica só no aparelho (QUESTIONARIO-FASE3 4.6).
export const VERSAO_AVISO = '2026-12-1'
const CHAVE = 'flora-aviso'

export function avisoAceito(): boolean {
  try {
    const guardado: unknown = JSON.parse(localStorage.getItem(CHAVE) ?? 'null')
    return (
      !!guardado &&
      typeof guardado === 'object' &&
      'versao_texto' in guardado &&
      guardado.versao_texto === VERSAO_AVISO
    )
  } catch {
    return false
  }
}

export function aceitarAviso(): void {
  localStorage.setItem(
    CHAVE,
    JSON.stringify({ versao_texto: VERSAO_AVISO, aceito_em: new Date().toISOString() }),
  )
}
