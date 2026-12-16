import { useCallback, useEffect, useRef, useState } from 'react'

export type EstadoCamera = 'abrindo' | 'pronta' | 'negada' | 'falhou'

/** Câmera traseira enquanto `ligada`; desliga ao sair da tela ou ir para segundo plano. */
export function useCamera(ligada: boolean) {
  const video = useRef<HTMLVideoElement>(null)
  const faixa = useRef<MediaStreamTrack>(undefined)
  const [estado, setEstado] = useState<EstadoCamera>('abrindo')
  const [temLanterna, setTemLanterna] = useState(false)
  const [lanterna, setLanterna] = useState(false)
  const [tentativa, setTentativa] = useState(0)
  const [visivel, setVisivel] = useState(!document.hidden)

  useEffect(() => {
    const mudou = () => setVisivel(!document.hidden)
    document.addEventListener('visibilitychange', mudou)
    return () => document.removeEventListener('visibilitychange', mudou)
  }, [])

  useEffect(() => {
    if (!ligada || !visivel) return
    let ativo = true
    let fluxo: MediaStream | undefined

    const abrir = async () => {
      setEstado('abrindo')
      setLanterna(false)
      setTemLanterna(false)
      try {
        fluxo = await navigator.mediaDevices.getUserMedia({
          audio: false,
          video: {
            facingMode: { ideal: 'environment' },
            width: { ideal: 2048 },
            height: { ideal: 1536 },
          },
        })
        if (!ativo || !video.current) {
          fluxo.getTracks().forEach((t) => t.stop())
          return
        }
        faixa.current = fluxo.getVideoTracks()[0]
        const recursos = faixa.current?.getCapabilities?.() as { torch?: boolean } | undefined
        setTemLanterna(recursos?.torch === true)
        video.current.srcObject = fluxo
        await video.current.play()
        if (ativo) setEstado('pronta')
      } catch (erro) {
        fluxo?.getTracks().forEach((t) => t.stop())
        if (!ativo) return
        setEstado(erro instanceof DOMException && erro.name === 'NotAllowedError' ? 'negada' : 'falhou')
      }
    }
    void abrir()

    return () => {
      ativo = false
      faixa.current = undefined
      fluxo?.getTracks().forEach((t) => t.stop())
    }
  }, [ligada, visivel, tentativa])

  const alternarLanterna = useCallback(async () => {
    const ligar = !lanterna
    try {
      await faixa.current?.applyConstraints({ advanced: [{ torch: ligar } as MediaTrackConstraintSet] })
      setLanterna(ligar)
    } catch {
      setTemLanterna(false)
    }
  }, [lanterna])

  return {
    video,
    estado,
    temLanterna,
    lanterna,
    alternarLanterna,
    tentarDeNovo: useCallback(() => setTentativa((n) => n + 1), []),
  }
}
