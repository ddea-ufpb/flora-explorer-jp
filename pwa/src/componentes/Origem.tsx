import type { Origem } from '../api/cliente'
import { Icone, type NomeIcone } from './Icone'

export const ORIGENS: Record<
  Origem,
  { nome: string; plural: string; explica: string; icone: NomeIcone }
> = {
  nativa: {
    nome: 'Nativa',
    plural: 'Nativas',
    explica: 'Ocorre naturalmente no Brasil.',
    icone: 'folha',
  },
  exotica: { nome: 'Exótica', plural: 'Exóticas', explica: 'Não é nativa do Brasil.', icone: 'globo' },
  exotica_invasora: {
    nome: 'Exótica invasora',
    plural: 'Invasoras',
    explica: 'Ameaça as nativas. Não arranque nem manuseie: seu registro já ajuda.',
    icone: 'alerta',
  },
}

export function lerOrigem(texto: string | null): Origem | undefined {
  return texto && Object.hasOwn(ORIGENS, texto) ? (texto as Origem) : undefined
}

/** Ícone e rótulo. Sem origem, a espécie está fora do catálogo da Paraíba. */
export function EtiquetaOrigem({ origem }: { origem: Origem | null }) {
  const { nome, icone } = origem
    ? ORIGENS[origem]
    : { nome: 'Origem não informada', icone: 'duvida' as const }
  return (
    <span className="estado">
      <Icone nome={icone} tamanho={20} />
      {nome}
    </span>
  )
}

interface Props {
  valor: Origem | undefined
  aoMudar: (origem: Origem | undefined) => void
  comInvasoras: boolean
}

export function FiltroOrigem({ valor, aoMudar, comInvasoras }: Props) {
  const opcoes: [Origem | undefined, string][] = [
    [undefined, 'Todas'],
    ['nativa', ORIGENS.nativa.plural],
    ['exotica', ORIGENS.exotica.plural],
  ]
  if (comInvasoras || valor === 'exotica_invasora') {
    opcoes.push(['exotica_invasora', ORIGENS.exotica_invasora.plural])
  }
  return (
    <Escolha
      legenda="Origem"
      nome="origem"
      opcoes={opcoes.map(([origem, rotulo]) => ({ valor: origem ?? '', rotulo }))}
      valor={valor ?? ''}
      aoMudar={(v) => aoMudar(lerOrigem(v))}
    />
  )
}

interface EscolhaProps {
  legenda: string
  nome: string
  opcoes: { valor: string; rotulo: string }[]
  valor: string
  aoMudar: (valor: string) => void
}

/** Uma opção entre poucas: botões de rádio, desenhados como uma régua. */
export function Escolha({ legenda, nome, opcoes, valor, aoMudar }: EscolhaProps) {
  return (
    <fieldset className="escolha">
      <legend>{legenda}</legend>
      <div>
        {opcoes.map((o) => (
          <label key={o.valor}>
            <input
              type="radio"
              className="so-leitor"
              name={nome}
              value={o.valor}
              checked={o.valor === valor}
              onChange={() => aoMudar(o.valor)}
            />
            {o.rotulo}
          </label>
        ))}
      </div>
    </fieldset>
  )
}
