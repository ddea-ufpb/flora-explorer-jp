import { useLocation } from 'react-router'

interface Estado {
  de?: unknown
}

/** Para um link que abre detalhe: guarda a tela de agora, com aba e filtros. */
export function useDaqui(): { de: string } {
  const { pathname, search } = useLocation()
  return { de: pathname + search }
}

/** Para onde o Voltar do detalhe leva. */
export function useVolta(padrao: string): string {
  const estado = useLocation().state as Estado | null
  return typeof estado?.de === 'string' && estado.de.startsWith('/') ? estado.de : padrao
}
