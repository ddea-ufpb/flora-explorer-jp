import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router'

import { ErroApi, lerEspecie } from '../api/cliente'
import { Icone } from '../componentes/Icone'
import { EtiquetaOrigem, ORIGENS } from '../componentes/Origem'
import { Situacao } from '../componentes/Situacao'
import { Tela } from '../componentes/Tela'
import { capitular, contar } from '../componentes/textos'
import { useVolta } from '../componentes/useVolta'
import { lerComSessao } from '../fila/sessao'
import { deOutraSessao, useCapturas } from '../fila/useFila'

export function Especie() {
  const { id = '' } = useParams()
  const volta = useVolta('/catalogo')
  const { capturas } = useCapturas()
  // Os mesmos 9 dígitos que o nginx deixa passar.
  const valido = /^[1-9][0-9]{0,8}$/.test(id)
  const consulta = useQuery({
    queryKey: ['especie', id],
    queryFn: () => lerComSessao((token) => lerEspecie(token, Number(id))),
    enabled: valido,
    retry: false,
    staleTime: 0,
  })
  const inexistente =
    !valido || (consulta.error instanceof ErroApi && [404, 422].includes(consulta.error.status))
  const especie = consulta.data?.dados
  const vencidas = !!consulta.data && deOutraSessao(capturas, consulta.data.autor_id)

  return (
    <Tela
      titulo="Espécie"
      voltarPara={volta}
      acoes={
        <Link className="botao cheio" to="/camera">
          <Icone nome="camera" />
          Fotografar uma planta
        </Link>
      }
    >
      {inexistente ? (
        <div className="grupo">
          <h2>Espécie não encontrada</h2>
          <p>Ela não está no catálogo da Paraíba que o app usa.</p>
          <Link className="botao" {...volta}>
            Voltar
          </Link>
        </div>
      ) : (
        <Situacao consulta={consulta} oque="esta espécie" />
      )}
      {especie && (
        <article className="prancha">
          <div className="etiqueta">
            <div>
              {especie.nome_popular ? (
                <>
                  <h2>{capitular(especie.nome_popular)}</h2>
                  <p className="cientifico" lang="la">
                    {especie.nome_cientifico}
                  </p>
                </>
              ) : (
                <h2 className="cientifico" lang="la">
                  {especie.nome_cientifico}
                </h2>
              )}
            </div>
            <dl>
              {especie.familia && (
                <div>
                  <dt>Família</dt>
                  <dd lang="la">{especie.familia}</dd>
                </div>
              )}
              <div>
                <dt>Origem</dt>
                <dd>
                  <EtiquetaOrigem origem={especie.origem} />
                  <p className="explica">{ORIGENS[especie.origem].explica}</p>
                </dd>
              </div>
              {especie.bioma && (
                <div>
                  <dt>Bioma</dt>
                  <dd>{especie.bioma}</dd>
                </div>
              )}
              <div>
                <dt>Por você</dt>
                <dd>
                  {especie.registros_meus > 0
                    ? contar(especie.registros_meus, 'registro', 'registros')
                    : vencidas
                      ? 'Não sabemos'
                      : 'Ainda não encontrada'}
                  {vencidas && (
                    <p className="explica">
                      Sem contar suas fotos mais antigas: o acesso a elas venceu.
                    </p>
                  )}
                </dd>
              </div>
              <div>
                <dt>Por todos</dt>
                <dd>{contar(especie.registros_todos, 'registro', 'registros')}</dd>
              </div>
            </dl>
            <p className="suave">Fonte: {especie.fonte}</p>
          </div>
        </article>
      )}
    </Tela>
  )
}
