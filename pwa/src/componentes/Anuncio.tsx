import { createContext, type ReactNode, use, useState } from 'react'

const Contexto = createContext<(texto: string) => void>(() => undefined)

/** Região aria-live única: sobrevive à troca de tela, então o anúncio não se perde. */
export function AnuncioProvider({ children }: { children: ReactNode }) {
  const [texto, setTexto] = useState('')
  return (
    <Contexto value={setTexto}>
      {children}
      <div className="so-leitor" role="status" aria-live="polite">
        {texto}
      </div>
    </Contexto>
  )
}

export const useAnunciar = () => use(Contexto)
