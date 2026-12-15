import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'

import { useRascunho } from '../captura/rascunho'
import { useAnunciar } from '../componentes/Anuncio'
import { Faixa, Tela } from '../componentes/Tela'
import { useUrlDaFoto } from '../componentes/useUrlDaFoto'
import { ESPERA_GPS_MS, LEITURA_DEPOIS_MS, PRECISAO_AVISO_M } from '../config'
import { FilaCheia, guardar } from '../fila/fila'
import { enviarAgora } from '../fila/useFila'

const coordenada = (v: number) => v.toFixed(5).replace('.', ',').replace('-', '−')

export function Confirmacao() {
  const navegar = useNavigate()
  const anunciar = useAnunciar()
  const r = useRascunho()
  const url = useUrlDaFoto(r.foto)
  const [guardando, setGuardando] = useState(false)
  const [erro, setErro] = useState<string>()
  const [busca, setBusca] = useState(0)
  const [demorou, setDemorou] = useState(false)
  const [venceu, setVenceu] = useState(false)
  const { leitura, estadoGps, ultimaPrecisao, ligarGps } = r

  useEffect(() => {
    if (leitura) return
    const relogio = window.setTimeout(() => setDemorou(true), ESPERA_GPS_MS)
    return () => window.clearTimeout(relogio)
  }, [leitura, busca])

  useEffect(() => {
    if (leitura || r.disparo === undefined) return
    const relogio = window.setTimeout(
      () => setVenceu(true),
      Math.max(0, r.disparo + LEITURA_DEPOIS_MS - Date.now()),
    )
    return () => window.clearTimeout(relogio)
  }, [leitura, r.disparo])

  if (!r.foto || r.disparo === undefined) {
    return guardando ? null : <Navigate to="/camera" replace />
  }
  const { foto, disparo } = r

  const confirmar = async () => {
    if (!leitura) return
    setGuardando(true)
    setErro(undefined)
    try {
      void navigator.storage?.persist?.().catch(() => undefined)
      const id = await guardar({
        foto: await foto.arrayBuffer(),
        latitude: leitura.latitude,
        longitude: leitura.longitude,
        precisao_m: leitura.precisao_m,
        capturado_em: new Date(disparo).toISOString(),
      })
      anunciar('Foto guardada no aparelho.')
      await navegar(`/registros/${id}`, { replace: true })
      r.descartar()
      enviarAgora()
    } catch (e) {
      setGuardando(false)
      setErro(
        e instanceof FilaCheia
          ? 'Você tem muitas fotos guardadas. Conecte-se para enviá-las.'
          : 'Não foi possível guardar a foto no aparelho. Libere espaço e tente de novo.',
      )
    }
  }

  const buscarDeNovo = () => {
    setDemorou(false)
    setBusca((n) => n + 1)
    ligarGps()
  }

  const aproximada = leitura && leitura.precisao_m > PRECISAO_AVISO_M
  return (
    <Tela
      titulo="Onde a planta está"
      voltarPara="/camera"
      acoes={
        <button
          type="button"
          className="botao cheio"
          disabled={!leitura || guardando}
          onClick={() => void confirmar()}
        >
          {guardando ? 'Guardando…' : 'Confirmar e guardar'}
        </button>
      }
    >
      <div className="prancha">
        {url && <img className="foto" src={url} alt="Foto que você vai enviar" />}
        <div className="etiqueta">
          {leitura ? (
            <dl>
              <div>
                <dt>Latitude</dt>
                <dd>{coordenada(leitura.latitude)}</dd>
              </div>
              <div>
                <dt>Longitude</dt>
                <dd>{coordenada(leitura.longitude)}</dd>
              </div>
              <div>
                <dt>Precisão</dt>
                <dd>±{Math.round(leitura.precisao_m)} m</dd>
              </div>
            </dl>
          ) : (
            <p role="status">
              {ultimaPrecisao === undefined
                ? 'Obtendo sua posição…'
                : `Aguardando um sinal melhor… Agora a precisão é de ±${Math.round(ultimaPrecisao)} m, e precisa ser de até 100 m.`}
            </p>
          )}
        </div>
      </div>
      {aproximada && (
        <Faixa>
          <p>Posição aproximada. Se puder, fique ao lado da planta antes de confirmar.</p>
        </Faixa>
      )}
      {!leitura && !venceu && estadoGps === 'negado' && (
        <Faixa>
          <p>
            O app está sem acesso à localização, e ela é necessária para registrar onde a planta vive.
            Outras pessoas nunca veem o ponto exato. Toque no ícone ao lado do endereço do site, abra
            Permissões e libere a localização.
          </p>
          <button type="button" className="botao discreto" onClick={buscarDeNovo}>
            Tentar de novo
          </button>
        </Faixa>
      )}
      {!leitura && venceu && (
        <Faixa>
          <p>Já faz tempo que você tirou a foto, e a posição de agora pode ser de outro lugar.</p>
          <Link className="botao discreto" to="/camera" onClick={r.descartar}>
            Tirar outra foto
          </Link>
        </Faixa>
      )}
      {!leitura && !venceu && estadoGps !== 'negado' && (demorou || estadoGps === 'falhou') && (
        <Faixa>
          <p>Não achamos sinal de GPS. Tente perto de uma área aberta.</p>
          <button type="button" className="botao discreto" onClick={buscarDeNovo}>
            Tentar de novo
          </button>
        </Faixa>
      )}
      {erro && (
        <div role="alert">
          <Faixa>
            <p>{erro}</p>
          </Faixa>
        </div>
      )}
      {leitura && <p className="suave">O ponto exato não aparece para outras pessoas.</p>}
    </Tela>
  )
}
