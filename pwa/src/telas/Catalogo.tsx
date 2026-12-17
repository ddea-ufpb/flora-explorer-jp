import { useQuery } from '@tanstack/react-query'
import { type KeyboardEvent, type ReactNode, useEffect, useRef } from 'react'
import { Link, useSearchParams } from 'react-router'

import {
  type EspecieDaCidade,
  type EspecieMinha,
  lerCatalogoDaCidade,
  lerMeuCatalogo,
  type Origem,
} from '../api/cliente'
import { Icone } from '../componentes/Icone'
import { EtiquetaOrigem, FiltroOrigem, lerOrigem, ORIGENS } from '../componentes/Origem'
import { Situacao } from '../componentes/Situacao'
import { Faixa, Tela } from '../componentes/Tela'
import { capitular, contar, dia, numero } from '../componentes/textos'
import { useDaqui } from '../componentes/useVolta'
import { CATALOGO_ATRASADO_MS, CATALOGO_ATRASADO_VEZES } from '../config'
import { lerComSessao, lerDaPessoa, SessaoVencida } from '../fila/sessao'
import { deOutraSessao, useCapturas } from '../fila/useFila'

const ABAS = [
  { id: 'minhas', nome: 'Minhas espécies' },
  { id: 'cidade', nome: 'Todas da cidade' },
] as const
type Aba = (typeof ABAS)[number]['id']

export function Catalogo() {
  const [busca, setBusca] = useSearchParams()
  const aba: Aba = busca.get('aba') === 'cidade' ? 'cidade' : 'minhas'
  const origem = lerOrigem(busca.get('origem'))
  const botoes = useRef(new Map<Aba, HTMLButtonElement>())

  // A aba e o filtro ficam na URL, para o Voltar da página da espécie encontrar tudo como estava.
  const ir = (proxima: Aba, filtro?: Origem) => {
    const nova = new URLSearchParams()
    if (proxima === 'cidade') nova.set('aba', 'cidade')
    if (filtro) nova.set('origem', filtro)
    setBusca(nova, { replace: true })
  }
  const aoTeclar = (evento: KeyboardEvent) => {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(evento.key)) return
    evento.preventDefault()
    const alvo =
      evento.key === 'Home' ? 'minhas' : evento.key === 'End' ? 'cidade' : aba === 'minhas' ? 'cidade' : 'minhas'
    ir(alvo)
    botoes.current.get(alvo)?.focus()
  }

  return (
    <Tela titulo="Meu catálogo" principal>
      <div className="abas" role="tablist" aria-label="Catálogo" onKeyDown={aoTeclar}>
        {ABAS.map(({ id, nome }) => (
          <button
            key={id}
            ref={(el) => {
              if (el) botoes.current.set(id, el)
            }}
            type="button"
            role="tab"
            id={`aba-${id}`}
            aria-selected={aba === id}
            aria-controls="painel-catalogo"
            tabIndex={aba === id ? 0 : -1}
            onClick={() => ir(id)}
          >
            {nome}
          </button>
        ))}
      </div>
      <div
        role="tabpanel"
        id="painel-catalogo"
        aria-labelledby={`aba-${aba}`}
        className="conteudo-aba"
      >
        {aba === 'minhas' ? (
          <Minhas origem={origem} aoFiltrar={(o) => ir('minhas', o)} />
        ) : (
          <Cidade origem={origem} aoFiltrar={(o) => ir('cidade', o)} />
        )}
      </div>
    </Tela>
  )
}

interface AbaProps {
  origem: Origem | undefined
  aoFiltrar: (origem: Origem | undefined) => void
}

const NesteAparelho = () => (
  <p className="suave">Seu catálogo fica neste aparelho até você criar uma conta (em breve).</p>
)

function Minhas({ origem, aoFiltrar }: AbaProps) {
  const { capturas } = useCapturas()
  const daqui = useDaqui()
  const consulta = useQuery({
    queryKey: ['meu-catalogo'],
    queryFn: () => lerDaPessoa(lerMeuCatalogo),
    retry: false,
    staleTime: 0,
  })
  const meu = consulta.data

  // O resultado chega à captura e ao catálogo por entregas separadas: se esta lista ainda não tem o que
  // o aparelho já viu identificado, pergunta de novo, poucas vezes. Um erro para a sequência.
  const vistas =
    capturas?.filter(
      (c) =>
        c.autor_id === meu?.autor_id &&
        (c.resumo?.resultado === 'identificado' || c.resumo?.resultado === 'nao_identificado'),
    ).length ?? 0
  const noCatalogo = meu?.dados.especies.reduce((n, e) => n + e.registros, meu.dados.sem_especie)
  const atrasado = noCatalogo !== undefined && vistas > noCatalogo
  const tentativas = useRef({ vistas: 0, feitas: 0 })
  const { refetch, dataUpdatedAt } = consulta
  useEffect(() => {
    if (tentativas.current.vistas !== vistas) tentativas.current = { vistas, feitas: 0 }
    if (!atrasado || tentativas.current.feitas >= CATALOGO_ATRASADO_VEZES) return
    const relogio = window.setTimeout(() => {
      tentativas.current.feitas += 1
      void refetch()
    }, CATALOGO_ATRASADO_MS)
    return () => window.clearTimeout(relogio)
  }, [atrasado, vistas, dataUpdatedAt, refetch])

  if (consulta.error instanceof SessaoVencida) {
    return (
      <>
        <Faixa>
          <p>
            O acesso deste aparelho ao seu catálogo venceu, depois de 30 dias. Suas descobertas
            continuam guardadas, mas não aparecem mais aqui. As próximas fotos começam um catálogo
            novo.
          </p>
        </Faixa>
        <NesteAparelho />
      </>
    )
  }

  const vazio = meu === null || meu?.dados.total_especies === 0

  return (
    <>
      <Situacao consulta={consulta} oque="seu catálogo" />
      {meu && deOutraSessao(capturas, meu.autor_id) && (
        <Faixa>
          <p>
            O acesso às suas descobertas mais antigas venceu, depois de 30 dias. Aqui está só o que
            você fotografou depois.
          </p>
        </Faixa>
      )}
      {meu && meu.dados.total_especies > 0 && (
        <h2>{contar(meu.dados.total_especies, 'espécie descoberta', 'espécies descobertas')}</h2>
      )}
      {vazio && (
        <div className="grupo">
          <h2>Nenhuma espécie ainda</h2>
          <p>Toda planta que você fotografar e o app identificar entra aqui.</p>
          <Link className="botao cheio" to="/camera">
            <Icone nome="camera" />
            Fotografar uma planta
          </Link>
        </div>
      )}
      {!!meu?.dados.sem_especie && (
        <p>
          {contar(meu.dados.sem_especie, 'planta ainda sem espécie', 'plantas ainda sem espécie')}.
        </p>
      )}
      {meu?.dados.inclui_sinteticos && <Demonstracao />}
      {meu && meu.dados.total_especies > 0 && (
        <Lista
          especies={meu.dados.especies}
          origem={origem}
          aoFiltrar={aoFiltrar}
          comInvasoras={meu.dados.especies.some((e) => e.origem === 'exotica_invasora')}
          detalhe={(e: EspecieMinha) =>
            `${contar(e.registros, 'registro', 'registros')}, desde ${dia(e.primeira_descoberta_em)}`
          }
          extra={(e: EspecieMinha) => {
            const captura = capturas?.find((c) => c.registro_id === e.primeiro_registro_id)
            return (
              captura && (
                <Link
                  className="botao discreto"
                  to={`/registros/${captura.client_uuid}`}
                  state={daqui}
                  aria-label={`Ver minha foto: ${e.nome_popular ?? e.nome_cientifico}`}
                >
                  Ver minha foto
                </Link>
              )
            )
          }}
        />
      )}
      {meu !== undefined && <NesteAparelho />}
    </>
  )
}

function Cidade({ origem, aoFiltrar }: AbaProps) {
  const consulta = useQuery({
    queryKey: ['catalogo-cidade'],
    queryFn: () => lerComSessao(lerCatalogoDaCidade),
    retry: false,
    staleTime: 0,
  })
  const cidade = consulta.data?.dados
  const total = cidade?.total_especies ?? 0
  return (
    <>
      <Situacao consulta={consulta} oque="o catálogo da cidade" />
      {cidade && total === 0 && (
        <div className="grupo">
          <h2>Nenhuma espécie ainda</h2>
          <p>As plantas identificadas por todos os exploradores aparecem aqui.</p>
        </div>
      )}
      {cidade && total > 0 && (
        <>
          <div className="grupo">
            <h2>{contar(total, 'espécie na cidade', 'espécies na cidade')}</h2>
            <Proporcao porOrigem={cidade.por_origem} total={total} />
          </div>
          {cidade.inclui_sinteticos && <Demonstracao />}
          <Lista
            especies={cidade.especies}
            origem={origem}
            aoFiltrar={aoFiltrar}
            comInvasoras={cidade.por_origem.exotica_invasora > 0}
            detalhe={(e: EspecieDaCidade) =>
              `${contar(e.registros, 'registro', 'registros')} de ${contar(e.exploradores, 'explorador', 'exploradores')}`
            }
          />
        </>
      )}
    </>
  )
}

export const Demonstracao = () => (
  <Faixa>
    <p>Inclui dados de demonstração.</p>
  </Faixa>
)

const PARTES: [Origem, string, string][] = [
  ['nativa', 'nativa', 'nativas'],
  ['exotica', 'exótica', 'exóticas'],
  ['exotica_invasora', 'exótica invasora', 'exóticas invasoras'],
]

function Proporcao({ porOrigem, total }: { porOrigem: Record<Origem, number>; total: number }) {
  const partes = PARTES.filter(([o]) => o !== 'exotica_invasora' || porOrigem[o] > 0)
  return (
    <>
      <div className="proporcao" aria-hidden="true">
        {partes.map(([o]) => (
          <span key={o} className={o} style={{ flexGrow: porOrigem[o] }} />
        ))}
      </div>
      <ul className="partes">
        {partes.map(([o, um, varios]) => (
          <li key={o} className={o}>
            {contar(porOrigem[o], um, varios)} ({numero(Math.round((100 * porOrigem[o]) / total))}%)
          </li>
        ))}
      </ul>
    </>
  )
}

interface ListaProps<E> {
  especies: E[]
  origem: Origem | undefined
  aoFiltrar: (origem: Origem | undefined) => void
  comInvasoras: boolean
  detalhe: (especie: E) => string
  extra?: (especie: E) => ReactNode
}

function Lista<E extends EspecieMinha | EspecieDaCidade>({
  especies,
  origem,
  aoFiltrar,
  comInvasoras,
  detalhe,
  extra,
}: ListaProps<E>) {
  const daqui = useDaqui()
  const visiveis = especies.filter((e) => !origem || e.origem === origem)
  return (
    <>
      <FiltroOrigem valor={origem} aoMudar={aoFiltrar} comInvasoras={comInvasoras} />
      {origem && (
        <p role="status" className={visiveis.length ? 'so-leitor' : undefined}>
          {visiveis.length
            ? `${contar(visiveis.length, 'espécie', 'espécies')} em ${ORIGENS[origem].plural}`
            : 'Nenhuma espécie desse tipo ainda.'}
        </p>
      )}
      {visiveis.length === 0 && (
        <button type="button" className="botao" onClick={() => aoFiltrar(undefined)}>
          Limpar filtro
        </button>
      )}
      {visiveis.length > 0 && (
        <ul className="envios">
          {visiveis.map((e) => (
            <li key={e.especie_id}>
              <Link className="envio especie" to={`/especies/${e.especie_id}`} state={daqui}>
                <span>
                  {e.nome_popular && <strong>{capitular(e.nome_popular)}</strong>}
                  {e.nome_popular ? (
                    <span className="cientifico" lang="la">
                      {e.nome_cientifico}
                    </span>
                  ) : (
                    <strong className="cientifico" lang="la">
                      {e.nome_cientifico}
                    </strong>
                  )}
                  {e.familia && (
                    <span className="estado">
                      Família <span lang="la">{e.familia}</span>
                    </span>
                  )}
                  <EtiquetaOrigem origem={e.origem} />
                  <span className="estado">{detalhe(e)}</span>
                </span>
                <Icone nome="avancar" />
              </Link>
              {extra?.(e)}
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
