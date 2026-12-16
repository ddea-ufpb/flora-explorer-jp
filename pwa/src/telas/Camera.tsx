import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'

import { avisoAceito } from '../aviso'
import { fotografar } from '../captura/foto'
import { useRascunho } from '../captura/rascunho'
import { useCamera } from '../captura/useCamera'
import { useAnunciar } from '../componentes/Anuncio'
import { Icone } from '../componentes/Icone'
import { useTitulo } from '../componentes/Tela'
import { useUrlDaFoto } from '../componentes/useUrlDaFoto'
import { FOTOS_MAX } from '../config'
import { ocupaEspaco } from '../fila/fila'
import { useCapturas } from '../fila/useFila'

export function Camera() {
  return avisoAceito() ? <Visor /> : <Navigate to="/aviso" replace />
}

function Visor() {
  const navegar = useNavigate()
  const anunciar = useAnunciar()
  const h1 = useTitulo('Câmera')
  const { foto, estadoGps, ligarGps, fotografada, descartar } = useRascunho()
  const { capturas } = useCapturas()
  const ocupadas = capturas?.filter(ocupaEspaco).length ?? 0
  const cheia = ocupadas >= FOTOS_MAX
  const { video, estado, temLanterna, lanterna, alternarLanterna, tentarDeNovo } = useCamera(
    !foto && !cheia,
  )
  const url = useUrlDaFoto(foto)
  const [falhouFoto, setFalhouFoto] = useState(false)
  const [tirando, setTirando] = useState(false)

  // O GPS liga depois que a câmera abre: um pedido de permissão de cada vez.
  useEffect(() => {
    if (estado === 'pronta' && estadoGps === 'parado') ligarGps()
  }, [estado, estadoGps, ligarGps])

  const disparar = async () => {
    if (!video.current || tirando) return
    const quando = Date.now()
    setTirando(true)
    setFalhouFoto(false)
    try {
      fotografada(await fotografar(video.current), quando)
      anunciar('Foto tirada. Usar esta foto ou refazer.')
    } catch {
      setFalhouFoto(true)
    } finally {
      setTirando(false)
    }
  }

  return (
    <div className="camera">
      <header>
        <h1 ref={h1} tabIndex={-1}>
          {foto ? 'Ficou boa?' : 'Câmera'}
        </h1>
        <div style={{ display: 'flex' }}>
          {!foto && temLanterna && (
            <button
              type="button"
              className="icone-botao"
              aria-pressed={lanterna}
              aria-label={lanterna ? 'Lanterna ligada' : 'Lanterna desligada'}
              onClick={() => void alternarLanterna()}
            >
              <Icone nome="lanterna" />
            </button>
          )}
          <Link className="icone-botao" to="/" aria-label="Fechar câmera">
            <Icone nome="fechar" tamanho={28} />
          </Link>
        </div>
      </header>

      <main className="visor">
        {url ? (
          <img src={url} alt="Foto que você acabou de tirar" />
        ) : (
          <>
            {!cheia && <video ref={video} playsInline muted aria-label="Imagem da câmera" />}
            {!cheia && estado === 'pronta' && <Moldura />}
            <div className="recado">
              {cheia ? (
                <>
                  <p>Você tem muitas fotos guardadas. Conecte-se para enviá-las.</p>
                  <Link className="botao" to="/">
                    Ver fotos guardadas
                  </Link>
                </>
              ) : (
                <RecadoDaCamera estado={estado} tentarDeNovo={tentarDeNovo} />
              )}
            </div>
          </>
        )}
      </main>

      <footer>
        {foto ? (
          <div className="par">
            <button type="button" className="botao" onClick={descartar}>
              Refazer
            </button>
            <button type="button" className="botao cheio" onClick={() => void navegar('/confirmar')}>
              Usar esta foto
            </button>
          </div>
        ) : (
          <>
            <p role={falhouFoto ? 'alert' : undefined}>
              {falhouFoto
                ? 'A foto não saiu. Tente de novo.'
                : ocupadas >= FOTOS_MAX * 0.8 && !cheia
                  ? 'Quase sem espaço para fotos guardadas.'
                  : 'Chegue perto de uma folha ou flor, com luz.'}
            </p>
            <button
              type="button"
              className="disparo"
              aria-label="Tirar foto"
              disabled={estado !== 'pronta' || cheia || tirando}
              onClick={() => void disparar()}
            >
              <Icone nome="camera" tamanho={36} />
            </button>
          </>
        )}
      </footer>
    </div>
  )
}

function RecadoDaCamera({
  estado,
  tentarDeNovo,
}: {
  estado: ReturnType<typeof useCamera>['estado']
  tentarDeNovo: () => void
}) {
  if (estado === 'pronta') return null
  if (estado === 'abrindo') return <p role="status">Abrindo a câmera…</p>
  return (
    <div role="alert" style={{ display: 'grid', gap: '1rem', justifyItems: 'start' }}>
      {estado === 'negada' ? (
        <p>
          O app está sem acesso à câmera, que serve só para fotografar plantas. Toque no ícone ao lado
          do endereço do site, abra Permissões e libere a câmera. Depois, tente de novo.
        </p>
      ) : (
        <p>Não foi possível abrir a câmera. Feche outros apps que possam estar usando e tente de novo.</p>
      )}
      <button type="button" className="botao" onClick={tentarDeNovo}>
        Tentar de novo
      </button>
    </div>
  )
}

function Moldura() {
  return (
    <svg className="moldura" viewBox="0 0 90 120" fill="none" stroke="currentColor" aria-hidden="true">
      <path
        d="M2 18V2h16M72 2h16v16M88 102v16H72M18 118H2v-16"
        strokeWidth="3"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  )
}
