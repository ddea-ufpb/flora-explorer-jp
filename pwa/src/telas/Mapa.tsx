import { useQuery } from '@tanstack/react-query'
import { lazy, type ReactNode, Suspense, useState } from 'react'
import { Link, useSearchParams } from 'react-router'

import { type Celula, lerCelulas, lerReferencia } from '../api/cliente'
import { useAnunciar } from '../componentes/Anuncio'
import { Icone } from '../componentes/Icone'
import { Escolha, EtiquetaOrigem, FiltroOrigem, lerOrigem, ORIGENS } from '../componentes/Origem'
import { Protecao } from '../componentes/Protecao'
import { Situacao } from '../componentes/Situacao'
import { Faixa, Tela } from '../componentes/Tela'
import { contar, dia, numero } from '../componentes/textos'
import { useDaqui } from '../componentes/useVolta'
import { ITENS_POR_VEZ } from '../config'
import { centro, FAIXAS, lugar } from '../mapa/geo'
import { Demonstracao } from './Catalogo'

const MapaLeaflet = lazy(() => import('../mapa/MapaLeaflet'))
const VAZIA: Celula[] = []

export function Mapa() {
  const [busca, setBusca] = useSearchParams()
  const anunciar = useAnunciar()
  const emLista = busca.get('ver') === 'lista'
  const comReferencia = busca.get('gbif') === '1'
  const origem = lerOrigem(busca.get('origem'))
  const [selecionada, setSelecionada] = useState<string>()

  const mudar = (chave: string, valor: string | undefined) =>
    setBusca(
      (atual) => {
        const nova = new URLSearchParams(atual)
        if (valor) nova.set(chave, valor)
        else nova.delete(chave)
        return nova
      },
      { replace: true },
    )

  const exploradores = useQuery({
    queryKey: ['celulas', origem],
    queryFn: () => lerCelulas(origem),
    retry: false,
    staleTime: 0,
  })
  const referencia = useQuery({
    queryKey: ['referencia', origem],
    queryFn: () => lerReferencia(origem),
    enabled: comReferencia,
    retry: false,
    staleTime: 3_600_000, // não muda; a API manda o mesmo prazo
  })
  // Sem filtro, só para saber se existe alguma invasora na cidade.
  const todas = useQuery({
    queryKey: ['celulas', undefined],
    queryFn: () => lerCelulas(),
    retry: false,
    staleTime: 0,
  })

  const minhas = exploradores.data?.features ?? VAZIA
  const sintetico = exploradores.data?.inclui_sinteticos
  const gbif = (comReferencia && referencia.data?.features) || VAZIA
  const naSelecao = {
    exploradores: minhas.find((c) => c.id === selecionada),
    gbif: gbif.find((c) => c.id === selecionada),
  }
  const alguma = naSelecao.exploradores ?? naSelecao.gbif

  const selecionar = (id: string | undefined) => {
    setSelecionada(id)
    const celula = minhas.find((c) => c.id === id) ?? gbif.find((c) => c.id === id)
    if (celula) anunciar(`${lugar(centro(celula))}: ${resumo(celula)}.`)
  }

  return (
    <Tela titulo="Mapa da flora" principal>
      <Escolha
        legenda="Ver como"
        nome="ver"
        opcoes={[
          { valor: '', rotulo: 'Mapa' },
          { valor: 'lista', rotulo: 'Lista' },
        ]}
        valor={emLista ? 'lista' : ''}
        aoMudar={(v) => mudar('ver', v)}
      />
      <FiltroOrigem
        valor={origem}
        aoMudar={(o) => mudar('origem', o)}
        comInvasoras={!!todas.data?.features.some((c) => c.properties.invasoras > 0)}
      />
      <Situacao consulta={exploradores} oque="os registros dos exploradores" />
      {comReferencia && <Situacao consulta={referencia} oque="os registros do GBIF" />}
      {exploradores.data && minhas.length === 0 && (
        <p>
          {origem
            ? `Nenhuma célula dos exploradores com ${ORIGENS[origem].plural.toLowerCase()}.`
            : `Ainda não há célula com registros de ${exploradores.data.k_minimo} pessoas ou mais.`}
        </p>
      )}
      {emLista && sintetico && <Demonstracao />}

      {!emLista && (
        <>
          <Protecao
            aviso={
              <Faixa>
                <p>Não conseguimos abrir o mapa. A lista tem as mesmas informações.</p>
                <button type="button" className="botao discreto" onClick={() => location.reload()}>
                  Recarregar
                </button>
              </Faixa>
            }
          >
            <Suspense fallback={<div className="mapa" />}>
              <MapaLeaflet
                exploradores={minhas}
                referencia={gbif}
                selecionada={selecionada}
                aoSelecionar={selecionar}
              />
            </Suspense>
          </Protecao>
          {sintetico && <Demonstracao />}
          {alguma ? (
            <section className="prancha painel-celula" aria-labelledby="titulo-celula">
              <h2 id="titulo-celula">{lugar(centro(alguma))}</h2>
              {naSelecao.exploradores && (
                <Detalhe key={`e${selecionada}`} celula={naSelecao.exploradores} titulo="Exploradores" />
              )}
              {naSelecao.gbif && (
                <Detalhe key={`g${selecionada}`} celula={naSelecao.gbif} titulo="GBIF" />
              )}
            </section>
          ) : (
            <p>Toque num lugar marcado para ver as plantas dali.</p>
          )}
          <Legenda comReferencia={comReferencia} />
        </>
      )}

      <label className="marcar">
        <input
          type="checkbox"
          checked={comReferencia}
          onChange={(e) => mudar('gbif', e.target.checked ? '1' : undefined)}
        />
        <span>
          Mostrar registros do GBIF
          <span className="estado">Coletas e observações de pesquisadores</span>
        </span>
      </label>
      {comReferencia && referencia.data && (
        <p className="suave">
          Fonte: {referencia.data.atribuicao.texto}. Consulta de{' '}
          {dia(`${referencia.data.atribuicao.consulta_em}T12:00:00Z`)}.
        </p>
      )}

      {emLista && (
        <>
          {minhas.length > 0 && (
            <ListaDeCelulas
              key={`e${origem}`}
              titulo="Exploradores"
              celulas={minhas}
              aoVerNoMapa={(id) => {
                selecionar(id)
                mudar('ver', undefined)
              }}
            />
          )}
          {gbif.length > 0 && (
            <ListaDeCelulas
              key={`g${origem}`}
              titulo="GBIF"
              celulas={gbif}
              aoVerNoMapa={(id) => {
                selecionar(id)
                mudar('ver', undefined)
              }}
            />
          )}
        </>
      )}

      <p className="suave">
        Cada lugar é um quadrado de 250 m. Para proteger quem fotografa, só aparecem lugares com
        registros de {exploradores.data?.k_minimo ?? 3} pessoas ou mais, e os registros entram com
        atraso.
      </p>
    </Tela>
  )
}

const resumo = ({ properties: p }: Celula) =>
  `${contar(p.registros, 'registro', 'registros')}, ${contar(p.especies, 'espécie', 'espécies')}`

/** Mostra uma parte e cresce por botão: há célula do GBIF com mais de mil espécies. */
function AosPoucos<T>({
  itens,
  oque,
  classe,
  children,
}: {
  itens: T[]
  oque: string
  classe: string
  children: (item: T) => ReactNode
}) {
  const [visiveis, setVisiveis] = useState(ITENS_POR_VEZ)
  const anunciar = useAnunciar()
  const restam = itens.length - visiveis
  return (
    <>
      <ul className={classe}>{itens.slice(0, visiveis).map(children)}</ul>
      {restam > 0 && (
        <button
          type="button"
          className="botao discreto"
          onClick={() => {
            const agora = Math.min(itens.length, visiveis + ITENS_POR_VEZ)
            setVisiveis(agora)
            anunciar(`Mostrando ${numero(agora)} de ${numero(itens.length)} ${oque}.`)
          }}
        >
          Mostrar mais {oque} ({numero(restam)})
        </button>
      )}
    </>
  )
}

function ListaDeCelulas({
  titulo,
  celulas,
  aoVerNoMapa,
}: {
  titulo: string
  celulas: Celula[]
  aoVerNoMapa: (id: string) => void
}) {
  const ordenadas = [...celulas].sort((a, b) => b.properties.registros - a.properties.registros)
  return (
    <section className="grupo" aria-label={titulo}>
      <h2>
        {titulo}: {contar(celulas.length, 'lugar', 'lugares')}
      </h2>
      <AosPoucos itens={ordenadas} oque="lugares" classe="envios">
        {(c) => <LinhaDaCelula key={c.id} celula={c} titulo={titulo} aoVerNoMapa={aoVerNoMapa} />}
      </AosPoucos>
    </section>
  )
}

function LinhaDaCelula({
  celula,
  titulo,
  aoVerNoMapa,
}: {
  celula: Celula
  titulo: string
  aoVerNoMapa: (id: string) => void
}) {
  const [aberta, setAberta] = useState(false)
  const id = `celula-${titulo}-${celula.id}`
  return (
    <li>
      <button
        type="button"
        className="envio especie"
        aria-expanded={aberta}
        aria-controls={id}
        onClick={() => setAberta(!aberta)}
      >
        <span>
          <strong>{lugar(centro(celula))}</strong>
          <span className="estado">{resumo(celula)}</span>
        </span>
        <span className={aberta ? 'seta aberta' : 'seta'}>
          <Icone nome="avancar" />
        </span>
      </button>
      <div id={id} hidden={!aberta} className="aberto">
        {aberta && (
          <>
            <Detalhe celula={celula} />
            <button type="button" className="botao" onClick={() => aoVerNoMapa(celula.id)}>
              Ver no mapa
            </button>
          </>
        )}
      </div>
    </li>
  )
}

function Detalhe({ celula, titulo }: { celula: Celula; titulo?: string }) {
  const p = celula.properties
  const daqui = useDaqui()
  // A API conta registros por origem, não espécies.
  const origens: [string, number, boolean][] = [
    ['De nativas', p.nativas, true],
    ['De exóticas', p.exoticas, true],
    ['De invasoras', p.invasoras, p.invasoras > 0],
    ['Sem origem', p.sem_origem, p.sem_origem > 0],
  ]
  return (
    <div className="etiqueta">
      {titulo && <h3>{titulo}</h3>}
      <dl>
        <div>
          <dt>Espécies</dt>
          <dd>{numero(p.especies)}</dd>
        </div>
        <div>
          <dt>Registros</dt>
          <dd>{numero(p.registros)}</dd>
        </div>
        {origens
          .filter(([, , mostrar]) => mostrar)
          .map(([nome, n]) => (
            <div key={nome}>
              <dt>{nome}</dt>
              <dd>{contar(n, 'registro', 'registros')}</dd>
            </div>
          ))}
      </dl>
      {p.lista.length > 0 && (
        <AosPoucos itens={p.lista} oque="espécies" classe="especies-celula">
          {(e) => (
            <li key={e.especie_id ?? e.nome_cientifico}>
              {e.especie_id ? (
                <Link className="cientifico" lang="la" to={`/especies/${e.especie_id}`} state={daqui}>
                  {e.nome_cientifico}
                </Link>
              ) : (
                <span className="cientifico" lang="la">
                  {e.nome_cientifico}
                </span>
              )}
              <EtiquetaOrigem origem={e.origem} />
              <span className="quantos">{contar(e.registros, 'registro', 'registros')}</span>
            </li>
          )}
        </AosPoucos>
      )}
      {p.sem_especie > 0 && <p>Planta sem espécie ({numero(p.sem_especie)})</p>}
    </div>
  )
}

function Legenda({ comReferencia }: { comReferencia: boolean }) {
  const camadas = comReferencia ? ['exploradores', 'gbif'] : ['exploradores']
  return (
    <div className="legenda">
      <h2>Registros por lugar</h2>
      {camadas.map((camada) => (
        <div key={camada}>
          <p>{camada === 'gbif' ? 'GBIF, só o contorno' : 'Exploradores, cheio'}</p>
          <ul>
            {FAIXAS.map(({ texto, raio }) => (
              <li key={texto}>
                <svg width={raio * 2 + 4} height={raio * 2 + 4} aria-hidden="true">
                  <circle className={`celula ${camada}`} cx={raio + 2} cy={raio + 2} r={raio} />
                </svg>
                {texto}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  )
}
