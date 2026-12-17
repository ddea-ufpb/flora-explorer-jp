import type { UseQueryResult } from '@tanstack/react-query'

import { useRede } from '../fila/useFila'
import { Faixa } from './Tela'

interface Props {
  consulta: Pick<UseQueryResult, 'data' | 'isError' | 'isFetching' | 'refetch'>
  /** O que se está carregando: "seu catálogo". */
  oque: string
}

/**
 * Carregando, erro e sem conexão, com texto próprio: nenhum deles pode parecer uma lista vazia. Com
 * dados de antes na tela, o aviso diz que eles podem estar velhos.
 */
export function Situacao({ consulta, oque }: Props) {
  const rede = useRede()
  const temDados = consulta.data !== undefined
  if (!rede) {
    return (
      <Faixa>
        <p>
          {temDados
            ? `Sem conexão. Você está vendo ${oque} como estava da última vez.`
            : `Sem conexão. Conecte-se para ver ${oque}.`}
        </p>
      </Faixa>
    )
  }
  if (consulta.isError) {
    return (
      <div role="alert">
        <Faixa>
          <p>
            {temDados ? `Não conseguimos atualizar ${oque}.` : `Não conseguimos carregar ${oque}.`}
          </p>
          <button
            type="button"
            className="botao discreto"
            disabled={consulta.isFetching}
            onClick={() => void consulta.refetch()}
          >
            Tentar de novo
          </button>
        </Faixa>
      </div>
    )
  }
  if (temDados) return null
  return (
    <div className="grupo">
      <p>Carregando {oque}…</p>
      <div className="andamento" />
    </div>
  )
}
