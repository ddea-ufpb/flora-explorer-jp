import { type ReactNode, useEffect, useRef } from 'react'
import { Link } from 'react-router'

import { Icone } from './Icone'

/** Título da página e foco no h1 a cada tela nova, para o leitor de tela saber que mudou. */
export function useTitulo(titulo: string) {
  const h1 = useRef<HTMLHeadingElement>(null)
  useEffect(() => {
    document.title = `${titulo} · Flora Explorer JP`
  }, [titulo])
  useEffect(() => h1.current?.focus(), [])
  return h1
}

interface Props {
  titulo: string
  voltarPara?: string
  acoes?: ReactNode
  children: ReactNode
}

export function Tela({ titulo, voltarPara, acoes, children }: Props) {
  const h1 = useTitulo(titulo)
  return (
    <div className="tela">
      <header className="placa">
        {voltarPara && (
          <Link className="icone-botao voltar" to={voltarPara} aria-label="Voltar">
            <Icone nome="voltar" tamanho={28} />
          </Link>
        )}
        <h1 ref={h1} tabIndex={-1}>
          {titulo}
        </h1>
      </header>
      <main className="conteudo">{children}</main>
      {acoes && <div className="acoes">{acoes}</div>}
    </div>
  )
}

export function Faixa({ children }: { children: ReactNode }) {
  return (
    <div className="faixa">
      <Icone nome="alerta" />
      <div>{children}</div>
    </div>
  )
}
