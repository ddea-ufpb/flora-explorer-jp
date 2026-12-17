import { useLocation } from 'react-router'

interface Estado {
  de?: unknown
  antes?: unknown
}

export interface Volta {
  to: string
  state?: unknown
}

/** Para um link que abre detalhe: guarda a tela de agora, com aba, filtros e o caminho até ela. */
export function useDaqui(): { de: string; antes: unknown } {
  const { pathname, search, state } = useLocation()
  return { de: pathname + search, antes: state as unknown }
}

/** Para onde o Voltar do detalhe leva, com o estado que aquela tela tinha. */
export function useVolta(padrao: string): Volta {
  const estado = useLocation().state as Estado | null
  return typeof estado?.de === 'string' && /^\/(?!\/)/.test(estado.de)
    ? { to: estado.de, state: estado.antes }
    : { to: padrao }
}
