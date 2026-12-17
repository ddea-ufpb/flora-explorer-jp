import { Component, type ReactNode } from 'react'

interface Props {
  aviso: ReactNode
  children: ReactNode
}

/** Segura um erro de desenho ou de carga no pedaço da tela em que ele aconteceu. */
export class Protecao extends Component<Props, { falhou: boolean }> {
  override state = { falhou: false }
  static getDerivedStateFromError() {
    return { falhou: true }
  }
  override render() {
    return this.state.falhou ? this.props.aviso : this.props.children
  }
}
