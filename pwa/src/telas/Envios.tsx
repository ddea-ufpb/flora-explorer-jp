import { useEffect, useRef } from 'react'
import { Link } from 'react-router'

import type { Captura } from '../armazem/banco'
import { ATUALIZAR_LISTA_MAX_MS, ATUALIZAR_LISTA_MIN_MS, FOTOS_MAX } from '../config'
import { capitular, dataHora } from '../componentes/textos'
import { Icone, type NomeIcone } from '../componentes/Icone'
import { Faixa, Tela } from '../componentes/Tela'
import { useUrlDaFoto } from '../componentes/useUrlDaFoto'
import { ocupaEspaco } from '../fila/fila'
import { conferir, final } from '../fila/resultado'
import { enviarAgora, useCapturas, useRede } from '../fila/useFila'

export function descrever(c: Captura): { titulo: string; estado: string; icone: NomeIcone } {
  switch (c.estado) {
    case 'guardada':
      return { titulo: 'Planta registrada', estado: 'Guardada no aparelho', icone: 'aparelho' }
    case 'enviando':
      return { titulo: 'Planta registrada', estado: 'Enviando', icone: 'enviar' }
    case 'recusada':
      return { titulo: 'Foto recusada', estado: 'Toque para ver o motivo', icone: 'alerta' }
  }
  switch (c.resumo?.resultado) {
    case 'identificado':
      return {
        titulo: c.resumo.nome_popular ?? c.resumo.nome_cientifico ?? 'Planta identificada',
        estado: 'Identificada',
        icone: 'certo',
      }
    case 'nao_identificado':
      return { titulo: 'Planta sem espécie', estado: 'Não identificada', icone: 'duvida' }
    case 'rejeitado':
      return { titulo: 'Foto não analisada', estado: 'Tente outra foto', icone: 'alerta' }
    case 'nao_encontrado':
      return { titulo: 'Registro não encontrado', estado: 'Não está mais disponível', icone: 'duvida' }
    default:
      return { titulo: 'Planta registrada', estado: 'Enviada, identificando', icone: 'relogio' }
  }
}

function Item({ captura }: { captura: Captura }) {
  const url = useUrlDaFoto(captura.foto, captura.client_uuid)
  const { titulo, estado, icone } = descrever(captura)
  const latim = captura.resumo?.resultado === 'identificado' && !captura.resumo.nome_popular
  return (
    <li>
      <Link className="envio" to={`/registros/${captura.client_uuid}`}>
        {url ? (
          <img className="miniatura" src={url} alt="" />
        ) : (
          <span className="miniatura">
            <Icone nome="folha" tamanho={32} />
          </span>
        )}
        <span>
          <strong className={latim ? 'cientifico' : undefined} lang={latim ? 'la' : undefined}>
            {capitular(titulo)}
          </strong>
          <span className="estado">
            <Icone nome={icone} tamanho={20} />
            {estado}
          </span>
          <span className="estado">{dataHora(captura.capturado_em)}</span>
        </span>
        <Icone nome="avancar" />
      </Link>
    </li>
  )
}

export function Envios() {
  const { capturas, falhou } = useCapturas()
  const rede = useRede()
  const guardadas = capturas?.filter((c) => c.estado === 'guardada' || c.estado === 'enviando') ?? []
  const cheia = (capturas?.filter(ocupaEspaco).length ?? 0) >= FOTOS_MAX
  const temLista = !!capturas?.length

  // Enquanto houver enviada sem resultado e a lista estiver à vista, pergunta de novo: em 5 s, e cada
  // vez mais devagar, até 1 min (a identificação pode esperar a cota do dia seguinte).
  const pendentes = capturas?.filter((c) => c.estado === 'enviada' && !final(c.resumo)) ?? []
  const chave = pendentes.map((c) => c.client_uuid).join()
  const atuais = useRef(pendentes)
  useEffect(() => {
    atuais.current = pendentes
  })
  useEffect(() => {
    if (!rede || !chave) return
    let ativo = true
    let relogio: number | undefined
    let espera = ATUALIZAR_LISTA_MIN_MS
    const atualizar = async () => {
      for (const c of document.hidden ? [] : atuais.current) {
        if (!ativo) return
        await conferir(c).catch(() => undefined)
      }
      if (!ativo) return
      relogio = window.setTimeout(() => void atualizar(), espera)
      espera = Math.min(espera * 1.5, ATUALIZAR_LISTA_MAX_MS)
    }
    void atualizar()
    return () => {
      ativo = false
      window.clearTimeout(relogio)
    }
  }, [rede, chave])

  return (
    <Tela
      titulo="Flora Explorer JP"
      principal
      acoes={
        <Link className="botao cheio" to="/camera">
          <Icone nome="camera" />
          Fotografar uma planta
        </Link>
      }
    >
      {falhou && (
        <Faixa>
          <p>Não conseguimos abrir as fotos guardadas. Feche as outras abas do app e abra de novo.</p>
        </Faixa>
      )}
      {cheia && (
        <Faixa>
          <p>Você tem muitas fotos guardadas. Conecte-se para enviá-las.</p>
        </Faixa>
      )}
      {!rede && (
        <Faixa>
          <p>
            Sem conexão.{' '}
            {guardadas.length > 0 && `${contar(guardadas.length)} no aparelho. `}
            Enviaremos quando a rede voltar.
          </p>
        </Faixa>
      )}
      {capturas?.length === 0 && (
        <>
          <div className="abertura">
            <Icone nome="folha" tamanho={56} />
            <h2>Que planta é essa?</h2>
          </div>
          <p>
            Fotografe uma árvore, flor ou folha de João Pessoa. Em alguns segundos você descobre a
            espécie e se ela é nativa ou exótica.
          </p>
          <p className="suave">Sem internet também dá: a foto fica guardada e segue depois.</p>
        </>
      )}
      {temLista && (
        <section aria-labelledby="titulo-envios" className="grupo">
          <h2 id="titulo-envios">Suas fotos</h2>
          {rede && guardadas.length > 0 && (
            <div>
              <p>{contar(guardadas.length)} no aparelho.</p>
              <button type="button" className="botao discreto" onClick={enviarAgora}>
                Enviar agora
              </button>
            </div>
          )}
          <ul className="envios">
            {capturas?.map((c) => (
              <Item key={c.client_uuid} captura={c} />
            ))}
          </ul>
        </section>
      )}
    </Tela>
  )
}

const contar = (n: number) => (n === 1 ? '1 foto guardada' : `${n} fotos guardadas`)
