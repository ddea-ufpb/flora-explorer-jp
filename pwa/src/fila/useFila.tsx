import { useCallback, useEffect, useRef, useState } from 'react'

import type { Captura } from '../armazem/banco'
import { pedirSync } from '../registrarSw'
import { enviarFila, listar } from './fila'
import { aoMudar } from './mudancas'

export function useCapturas(): { capturas: Captura[] | undefined; falhou: boolean } {
  const [capturas, setCapturas] = useState<Captura[]>()
  const [falhou, setFalhou] = useState(false)
  useEffect(() => {
    let ativo = true
    const ler = () =>
      listar().then(
        (lista) => ativo && setCapturas(lista),
        () => ativo && setFalhou(true),
      )
    void ler()
    const parar = aoMudar(() => void ler())
    return () => {
      ativo = false
      parar()
    }
  }, [])
  return { capturas, falhou }
}

/** Há foto enviada por outra sessão, já vencida: o que se lê com esta não inclui aquelas descobertas. */
export const deOutraSessao = (capturas: Captura[] | undefined, autorId: string) =>
  !!capturas?.some((c) => c.autor_id !== undefined && c.autor_id !== autorId)

export function useRede(): boolean {
  const [rede, setRede] = useState(navigator.onLine)
  useEffect(() => {
    const mudou = () => setRede(navigator.onLine)
    window.addEventListener('online', mudou)
    window.addEventListener('offline', mudou)
    return () => {
      window.removeEventListener('online', mudou)
      window.removeEventListener('offline', mudou)
    }
  }, [])
  return rede
}

/**
 * Gatilhos do envio com o app aberto: abrir, rede de volta, voltar ao primeiro plano, foto nova e fim
 * da espera. Uma vez só, na raiz do app.
 */
export function useEnvioAutomatico(): void {
  const relogio = useRef<number>(undefined)

  const tentar = useCallback(async function tentar(forcar: boolean | 'rede' = false) {
    window.clearTimeout(relogio.current)
    if (!navigator.onLine) return
    const proxima = await enviarFila({ forcar }).catch(() => Date.now() + 30_000)
    window.clearTimeout(relogio.current)
    if (proxima === undefined) return
    void pedirSync()
    relogio.current = window.setTimeout(() => void tentar(), Math.max(500, proxima - Date.now()))
  }, [])

  useEffect(() => {
    const naRede = () => void tentar('rede')
    const pedido = () => void tentar(true)
    const aoVoltar = () => {
      if (!document.hidden) void tentar()
    }
    void tentar()
    window.addEventListener('online', naRede)
    window.addEventListener('flora:enviar', pedido)
    document.addEventListener('visibilitychange', aoVoltar)
    return () => {
      window.clearTimeout(relogio.current)
      window.removeEventListener('online', naRede)
      window.removeEventListener('flora:enviar', pedido)
      document.removeEventListener('visibilitychange', aoVoltar)
    }
  }, [tentar])
}

/** Pede um envio agora: foto recém-guardada ou botão "Enviar agora". */
export function enviarAgora(): void {
  void pedirSync()
  window.dispatchEvent(new Event('flora:enviar'))
}
