import { useNavigate } from 'react-router'

import { aceitarAviso } from '../aviso'
import { Icone } from '../componentes/Icone'
import { Tela } from '../componentes/Tela'

export function Aviso() {
  const navegar = useNavigate()
  return (
    <Tela
      titulo="Antes da primeira foto"
      acoes={
        <>
          <button
            type="button"
            className="botao cheio"
            onClick={() => {
              aceitarAviso()
              void navegar('/camera', { replace: true })
            }}
          >
            Aceito
          </button>
          <button type="button" className="botao" onClick={() => void navegar('/', { replace: true })}>
            Agora não
          </button>
        </>
      }
    >
      <p className="texto-aviso">
        Para identificar a planta, sua foto é enviada ao Pl@ntNet, um serviço de pesquisa externo com
        servidores na Europa. Sua localização não é enviada. Evite fotografar pessoas, placas de carro
        ou o interior de casas. Sua foto não aparece no mapa público.
      </p>
      <ul className="permissoes">
        <li>
          <Icone nome="camera" />
          <p>O navegador vai pedir a câmera. Ela serve só para fotografar plantas.</p>
        </li>
        <li>
          <Icone nome="local" />
          <p>
            Vai pedir também a localização, para registrar onde a planta vive. Outras pessoas nunca
            veem o ponto exato.
          </p>
        </li>
      </ul>
    </Tela>
  )
}
