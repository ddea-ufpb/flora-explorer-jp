import { useQuery } from '@tanstack/react-query'
import { type ReactNode, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'

import type { Especie } from '../api/cliente'
import type { Captura } from '../armazem/banco'
import { useAnunciar } from '../componentes/Anuncio'
import { Confirmar } from '../componentes/Confirmar'
import { capitular, dataHora, hora } from '../componentes/textos'
import { Icone } from '../componentes/Icone'
import { Faixa, Tela } from '../componentes/Tela'
import { useUrlDaFoto } from '../componentes/useUrlDaFoto'
import {
  CONFIANCA_ALTA,
  CONSULTAS_MAX,
  INTERVALO_CONSULTA_MS,
  PRIMEIRA_CONSULTA_MS,
} from '../config'
import { descartar } from '../fila/fila'
import { apagar, type Conferencia, conferir, final, SessaoVencida } from '../fila/resultado'
import { enviarAgora, useCapturas, useRede } from '../fila/useFila'

const ORIGENS: Record<Especie['origem'], { nome: string; explica: string }> = {
  nativa: { nome: 'Nativa', explica: 'Ocorre naturalmente no Brasil.' },
  exotica: { nome: 'Exótica', explica: 'Não é nativa do Brasil.' },
  exotica_invasora: {
    nome: 'Exótica invasora',
    explica: 'Ameaça as nativas. Não arranque nem manuseie: seu registro já ajuda.',
  },
}

const FotografarOutra = () => (
  <Link className="botao cheio" to="/camera">
    <Icone nome="camera" />
    Fotografar outra
  </Link>
)

export function Resultado() {
  const { id } = useParams()
  const { capturas } = useCapturas()
  const captura = capturas?.find((c) => c.client_uuid === id)

  if (!capturas) return <Tela titulo="Sua planta" voltarPara="/">{null}</Tela>
  if (!captura) {
    return (
      <Tela titulo="Sua planta" voltarPara="/" acoes={<FotografarOutra />}>
        <p>Este registro não está mais neste aparelho.</p>
      </Tela>
    )
  }
  return captura.registro_id ? <Enviada captura={captura} /> : <NaFila captura={captura} />
}

function NaFila({ captura }: { captura: Captura }) {
  const navegar = useNavigate()
  const rede = useRede()
  const url = useUrlDaFoto(captura.foto, captura.client_uuid)
  const recusada = captura.estado === 'recusada'
  return (
    <Tela titulo="Sua planta" voltarPara="/" acoes={<FotografarOutra />}>
      <Prancha url={url} alt="Sua foto, ainda não enviada">
        <h2>
          {recusada
            ? 'Foto recusada'
            : captura.estado === 'enviando'
              ? 'Enviando…'
              : 'Guardada no aparelho'}
        </h2>
        {recusada && <p>{captura.motivo}</p>}
        {captura.estado === 'enviando' && <div className="andamento" />}
        {captura.estado === 'guardada' && (
          <p>
            {!rede
              ? 'Sem conexão. Enviaremos quando a rede voltar; pode fechar o app.'
              : captura.proxima_em > 0
                ? `O envio não deu certo agora. Tentaremos de novo às ${hora(captura.proxima_em)}.`
                : 'O envio começa em instantes.'}
          </p>
        )}
        <p className="suave">{dataHora(captura.capturado_em)}</p>
      </Prancha>
      {captura.estado === 'guardada' && rede && (
        <button type="button" className="botao" onClick={enviarAgora}>
          Enviar agora
        </button>
      )}
      {recusada && (
        <Confirmar
          rotulo="Descartar foto"
          pergunta="A foto sai do aparelho e não dá para desfazer."
          aoConfirmar={async () => {
            await descartar(captura.client_uuid)
            await navegar('/', { replace: true })
          }}
        />
      )}
    </Tela>
  )
}

/** Consulta em 1 s, depois a cada 2 s, por até 60 s. O TanStack Query pausa em segundo plano. */
function useConferencia(captura: Captura) {
  const [liberada, setLiberada] = useState(() => final(captura.resumo))
  const [esgotada, setEsgotada] = useState(false)
  const consultas = useRef(0)

  useEffect(() => {
    const relogio = window.setTimeout(() => setLiberada(true), PRIMEIRA_CONSULTA_MS)
    return () => window.clearTimeout(relogio)
  }, [])

  const consulta = useQuery<Conferencia>({
    queryKey: ['registro', captura.registro_id],
    queryFn: async () => {
      consultas.current += 1
      try {
        return await conferir(captura)
      } finally {
        if (consultas.current >= CONSULTAS_MAX) setEsgotada(true)
      }
    },
    enabled: liberada,
    retry: false,
    staleTime: 0,
    gcTime: 0,
    refetchOnWindowFocus: (q) => !final(q.state.data?.resumo),
    refetchInterval: (q) =>
      final(q.state.data?.resumo) ||
      q.state.error instanceof SessaoVencida ||
      consultas.current >= CONSULTAS_MAX
        ? false
        : INTERVALO_CONSULTA_MS,
  })
  return {
    consulta,
    esgotada,
    conferirDeNovo: () => {
      consultas.current = 0
      setEsgotada(false)
      void consulta.refetch()
    },
  }
}

function Enviada({ captura }: { captura: Captura }) {
  const navegar = useNavigate()
  const anunciar = useAnunciar()
  const rede = useRede()
  const { consulta, esgotada, conferirDeNovo } = useConferencia(captura)
  const [erroApagar, setErroApagar] = useState(false)
  const [trocas, setTrocas] = useState(0)
  const [fotoUrl, setFotoUrl] = useState<string>()
  const vencida = consulta.error instanceof SessaoVencida
  const { registro, especie } = consulta.data ?? {}
  // Cada consulta traz outra assinatura para a mesma foto: trocar a URL baixaria tudo de novo.
  if (!fotoUrl && registro?.foto_url) setFotoUrl(registro.foto_url)
  const resumo = consulta.data?.resumo ?? captura.resumo ?? { resultado: 'pendente' as const }
  const nome = resumo.nome_popular ?? resumo.nome_cientifico ?? 'planta identificada'

  // Anuncia só a mudança vista nesta tela, não o resultado que já estava pronto.
  const anterior = useRef(resumo.resultado)
  const [revelar, setRevelar] = useState(false)
  useEffect(() => {
    if (anterior.current === resumo.resultado) return
    anterior.current = resumo.resultado
    setRevelar(resumo.resultado === 'identificado')
    if (resumo.resultado === 'identificado') anunciar(`Identificada: ${nome}.`)
    if (resumo.resultado === 'nao_identificado') anunciar('Não identificamos a espécie.')
    if (resumo.resultado === 'rejeitado') anunciar('Não conseguimos analisar esta foto.')
  }, [resumo.resultado, nome, anunciar])

  useEffect(() => {
    if (anterior.current === 'pendente') anunciar('Foto enviada. Identificando.')
  }, [anunciar])

  const identificada = resumo.resultado === 'identificado'
  const alt = identificada ? `Sua foto de ${nome}` : 'Sua foto, ainda sem identificação'
  const origem = especie && ORIGENS[especie.origem]
  const confianca = registro?.identificacao?.confianca

  return (
    <Tela titulo="Sua planta" voltarPara="/" acoes={<FotografarOutra />}>
      <Prancha
        url={fotoUrl}
        alt={alt}
        revelada={revelar}
        aoFalhar={() => {
          // A URL vale 5 minutos. Uma troca só, para não insistir numa foto que não abre.
          if (trocas > 0) return
          setTrocas(1)
          void consulta
            .refetch()
            .then(({ data }) => setFotoUrl(data?.registro?.foto_url ?? undefined))
        }}
      >
        {resumo.resultado === 'pendente' && vencida && <h2>Resultado indisponível</h2>}
        {resumo.resultado === 'pendente' && !vencida && (
          <>
            <h2>{esgotada ? 'Ainda identificando' : 'Identificando…'}</h2>
            {esgotada ? (
              <p>
                A identificação está demorando. Pode sair: o resultado aparece em Suas fotos quando
                ficar pronto.
              </p>
            ) : (
              <div className="andamento" />
            )}
          </>
        )}
        {identificada && (
          <>
            <div>
              {resumo.nome_popular && <h2>{capitular(resumo.nome_popular)}</h2>}
              {resumo.nome_cientifico &&
                (resumo.nome_popular ? (
                  <p className="cientifico" lang="la">
                    {resumo.nome_cientifico}
                  </p>
                ) : (
                  <h2 className="cientifico" lang="la">
                    {resumo.nome_cientifico}
                  </h2>
                ))}
            </div>
            <dl>
              {especie?.familia && (
                <div>
                  <dt>Família</dt>
                  <dd lang="la">{especie.familia}</dd>
                </div>
              )}
              {origem && (
                <div>
                  <dt>Origem</dt>
                  <dd>
                    {origem.nome}
                    <p className="suave" style={{ fontWeight: 400 }}>
                      {origem.explica}
                    </p>
                  </dd>
                </div>
              )}
              {typeof confianca === 'number' && (
                <div>
                  <dt>Confiança</dt>
                  <dd>{confianca >= CONFIANCA_ALTA ? 'Alta' : 'Boa'}</dd>
                </div>
              )}
            </dl>
          </>
        )}
        {resumo.resultado === 'nao_identificado' && (
          <>
            <h2>Não temos certeza</h2>
            <p>Não deu para dizer que planta é. Tente outra foto, mais perto de uma folha ou flor.</p>
          </>
        )}
        {resumo.resultado === 'rejeitado' && (
          <>
            <h2>Não conseguimos analisar esta foto</h2>
            <p>Tente fotografar de novo.</p>
          </>
        )}
        {resumo.resultado === 'nao_encontrado' && (
          <>
            <h2>Registro não encontrado</h2>
            <p>Ele foi apagado ou não está mais disponível para este aparelho.</p>
          </>
        )}
        <p className="suave">{dataHora(captura.capturado_em)}</p>
      </Prancha>
      {vencida && (
        <Faixa>
          <p>
            O acesso deste aparelho a este registro venceu, depois de 30 dias. Ele continua guardado,
            mas a foto não abre mais e não dá para apagá-lo por aqui.
          </p>
        </Faixa>
      )}
      {!rede && (
        <Faixa>
          <p>Sem conexão. Vamos conferir quando a rede voltar.</p>
        </Faixa>
      )}
      {resumo.resultado === 'pendente' && esgotada && !vencida && rede && (
        <button type="button" className="botao" onClick={conferirDeNovo}>
          Conferir de novo
        </button>
      )}
      {erroApagar && (
        <div role="alert">
          <Faixa>
            <p>Não foi possível apagar agora. Confira a conexão e tente de novo.</p>
          </Faixa>
        </div>
      )}
      {!vencida && (
        <Confirmar
          rotulo={resumo.resultado === 'nao_encontrado' ? 'Tirar da lista' : 'Apagar registro'}
          pergunta={
            resumo.resultado === 'nao_encontrado'
              ? 'O registro sai da lista deste aparelho.'
              : 'A foto, o local e o resultado são apagados do servidor. Não dá para desfazer.'
          }
          aoConfirmar={async () => {
            setErroApagar(false)
            try {
              await apagar({ ...captura, resumo })
              anunciar(
                resumo.resultado === 'nao_encontrado' ? 'Item tirado da lista.' : 'Registro apagado.',
              )
              await navegar('/', { replace: true })
            } catch {
              setErroApagar(true)
            }
          }}
        />
      )}
    </Tela>
  )
}

interface PranchaProps {
  url: string | undefined
  alt: string
  revelada?: boolean
  aoFalhar?: () => void
  children: ReactNode
}

function Prancha({ url, alt, revelada, aoFalhar, children }: PranchaProps) {
  return (
    <article className="prancha">
      {url ? (
        <img className="foto" src={url} alt={alt} onError={aoFalhar} />
      ) : (
        <div className="foto">
          <Icone nome="folha" tamanho={64} />
        </div>
      )}
      <div className={revelada ? 'etiqueta revelada' : 'etiqueta'}>{children}</div>
    </article>
  )
}
