import { useEffect, useRef, useState } from 'react'

interface Props {
  rotulo: string
  pergunta: string
  aoConfirmar: () => Promise<void> | void
}

/** Ação sem volta: o botão vira pergunta no próprio lugar. */
export function Confirmar({ rotulo, pergunta, aoConfirmar }: Props) {
  const [aberto, setAberto] = useState(false)
  const [ocupado, setOcupado] = useState(false)
  const cancelar = useRef<HTMLButtonElement>(null)
  const grupo = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!aberto) return
    cancelar.current?.focus({ preventScroll: true })
    grupo.current?.scrollIntoView?.({ block: 'nearest' })
  }, [aberto])

  if (!aberto) {
    return (
      <button type="button" className="botao discreto perigo" onClick={() => setAberto(true)}>
        {rotulo}
      </button>
    )
  }
  return (
    <div className="grupo" ref={grupo} role="group" aria-label={rotulo}>
      <p>{pergunta}</p>
      <button type="button" className="botao" ref={cancelar} onClick={() => setAberto(false)}>
        Cancelar
      </button>
      <button
        type="button"
        className="botao perigo"
        disabled={ocupado}
        onClick={() => {
          setOcupado(true)
          void Promise.resolve(aoConfirmar()).finally(() => setOcupado(false))
        }}
      >
        {rotulo}
      </button>
    </div>
  )
}
