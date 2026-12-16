// Foto tirada e ainda não guardada, mais as leituras do GPS. Vive só na memória, entre a câmera e a
// confirmação; sair do fluxo desliga o GPS.
import {
  createContext,
  type ReactNode,
  use,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'

import { type Leitura, melhorLeitura } from './local'

export type EstadoGps = 'parado' | 'buscando' | 'negado' | 'falhou'

interface Valor {
  foto: Blob | undefined
  disparo: number | undefined
  estadoGps: EstadoGps
  /** Leitura que será gravada, ou undefined enquanto nenhuma serve. */
  leitura: Leitura | undefined
  /** Última precisão recebida, mesmo ruim, para mostrar enquanto se espera. */
  ultimaPrecisao: number | undefined
  ligarGps(): void
  desligarGps(): void
  fotografada(foto: Blob, disparo: number): void
  descartar(): void
}

const Contexto = createContext<Valor | undefined>(undefined)

export function RascunhoProvider({ children }: { children: ReactNode }) {
  const [foto, setFoto] = useState<Blob>()
  const [disparo, setDisparo] = useState<number>()
  const [leituras, setLeituras] = useState<Leitura[]>([])
  const [estadoGps, setEstadoGps] = useState<EstadoGps>('parado')
  const vigia = useRef<number>(undefined)

  const desligarGps = useCallback(() => {
    if (vigia.current !== undefined) navigator.geolocation.clearWatch(vigia.current)
    vigia.current = undefined
  }, [])

  const ligarGps = useCallback(() => {
    desligarGps()
    if (!('geolocation' in navigator)) {
      setEstadoGps('falhou')
      return
    }
    setEstadoGps('buscando')
    vigia.current = navigator.geolocation.watchPosition(
      ({ coords }) => {
        const nova = {
          latitude: coords.latitude,
          longitude: coords.longitude,
          precisao_m: coords.accuracy,
          em: Date.now(),
        }
        setEstadoGps('buscando')
        setLeituras((antes) => [...antes.slice(-59), nova])
      },
      (erro) => setEstadoGps(erro.code === erro.PERMISSION_DENIED ? 'negado' : 'falhou'),
      { enableHighAccuracy: true, maximumAge: 0, timeout: 20_000 },
    )
  }, [desligarGps])

  useEffect(() => desligarGps, [desligarGps])

  const fotografada = useCallback((nova: Blob, quando: number) => {
    setFoto(nova)
    setDisparo(quando)
  }, [])
  const descartar = useCallback(() => {
    setFoto(undefined)
    setDisparo(undefined)
  }, [])

  const valor = useMemo<Valor>(
    () => ({
      foto,
      disparo,
      estadoGps,
      leitura: disparo === undefined ? undefined : melhorLeitura(leituras, disparo),
      ultimaPrecisao: leituras.at(-1)?.precisao_m,
      ligarGps,
      desligarGps,
      fotografada,
      descartar,
    }),
    [foto, disparo, estadoGps, leituras, ligarGps, desligarGps, fotografada, descartar],
  )
  return <Contexto value={valor}>{children}</Contexto>
}

export function useRascunho(): Valor {
  const valor = use(Contexto)
  if (!valor) throw new Error('useRascunho fora do RascunhoProvider')
  return valor
}
