import { NavLink } from 'react-router'

import { Icone, type NomeIcone } from './Icone'

const DESTINOS: { para: string; nome: string; icone: NomeIcone }[] = [
  { para: '/', nome: 'Fotos', icone: 'camera' },
  { para: '/catalogo', nome: 'Catálogo', icone: 'catalogo' },
  { para: '/mapa', nome: 'Mapa', icone: 'mapa' },
]

/** Só nas três telas principais. O NavLink marca a atual com aria-current. */
export function Navegacao() {
  return (
    <nav className="navegacao" aria-label="Principal">
      {DESTINOS.map(({ para, nome, icone }) => (
        <NavLink key={para} to={para} end>
          <Icone nome={icone} />
          {nome}
        </NavLink>
      ))}
    </nav>
  )
}
