// Só este arquivo carrega o Leaflet, e só quando o mapa abre: a câmera não espera por ele.
import 'leaflet/dist/leaflet.css'

import L from 'leaflet'
import { useEffect, useEffectEvent, useRef } from 'react'

import type { Celula } from '../api/cliente'
import { centro, faixa, maisProximo } from './geo'

// O município, com folga.
const LIMITES = L.latLngBounds([-7.26, -35.0], [-7.04, -34.78])
const ZOOM_QUADRADO = 15 // daqui em diante a célula de 250 m passa de 50 px
const ZOOM_DA_LISTA = 14 // quem vem de "Ver no mapa" já chega perto
const RAIO_TOQUE = 24

const vertices = (c: Celula) =>
  (c.geometry.coordinates[0] ?? []).map(([lon, lat]) => [lat, lon] as [number, number])

interface Props {
  exploradores: Celula[]
  referencia: Celula[]
  selecionada: string | undefined
  aoSelecionar: (celula: string | undefined) => void
}

export default function MapaLeaflet({ exploradores, referencia, selecionada, aoSelecionar }: Props) {
  const div = useRef<HTMLDivElement>(null)
  const mapa = useRef<L.Map>(undefined)
  const celulas = useRef<Celula[]>([])
  const selecionar = useEffectEvent(aoSelecionar)
  const daLista = useRef(selecionada !== undefined)

  useEffect(() => {
    if (!div.current) return
    const m = L.map(div.current, {
      zoomControl: false,
      minZoom: 11,
      maxZoom: 18,
      // Folga para uma célula da borda caber no centro, mesmo no zoom da cidade.
      maxBounds: LIMITES.pad(0.8),
      // Uma roda do mouse ou um dedo na página não pode ficar preso no mapa.
      scrollWheelZoom: false,
    }).fitBounds(LIMITES)
    m.attributionControl.setPrefix(false)
    L.control.zoom({ zoomInTitle: 'Aproximar', zoomOutTitle: 'Afastar' }).addTo(m)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      // O OpenStreetMap exige saber de que site vem o pedido; a página não manda Referer a ninguém.
      referrerPolicy: 'origin',
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>',
    }).addTo(m)
    m.on('click', (evento) => {
      const alvos = celulas.current.map((c) => {
        const { lat, lon } = centro(c)
        const { x, y } = m.latLngToContainerPoint([lat, lon])
        return { id: c.id, x, y }
      })
      // De perto, vale o quadrado inteiro; o raio só ajuda quem toca ao lado.
      const dentro =
        m.getZoom() >= ZOOM_QUADRADO &&
        celulas.current.find((c) => L.latLngBounds(vertices(c)).contains(evento.latlng))
      selecionar(dentro ? dentro.id : maisProximo(alvos, evento.containerPoint, RAIO_TOQUE)?.id)
    })
    const observador = new ResizeObserver(() => m.invalidateSize())
    observador.observe(div.current)
    mapa.current = m
    return () => {
      observador.disconnect()
      m.remove()
      mapa.current = undefined
    }
  }, [])

  useEffect(() => {
    const m = mapa.current
    if (!m) return
    celulas.current = [...exploradores, ...referencia]
    const grupo = L.layerGroup().addTo(m)
    const desenhar = () => {
      grupo.clearLayers()
      const quadrado = m.getZoom() >= ZOOM_QUADRADO
      const camada = (lista: Celula[], classe: string) => {
        for (const c of lista) {
          const className = `celula ${classe}${c.id === selecionada ? ' selecionada' : ''}`
          const opcoes = { className, interactive: false }
          const { lat, lon } = centro(c)
          const forma = quadrado
            ? L.polygon(vertices(c), opcoes)
            : L.circleMarker([lat, lon], { ...opcoes, radius: faixa(c.properties.registros).raio })
          forma.addTo(grupo)
        }
      }
      camada(referencia, 'gbif')
      camada(exploradores, 'exploradores')
    }
    desenhar()
    m.on('zoomend', desenhar)
    return () => {
      m.off('zoomend', desenhar)
      grupo.remove()
    }
  }, [exploradores, referencia, selecionada])

  // Escolher também centraliza: é o jeito de mover o mapa sem arrastar.
  useEffect(() => {
    const alvo = celulas.current.find((c) => c.id === selecionada)
    if (!alvo) return
    const { lat, lon } = centro(alvo)
    if (daLista.current) {
      daLista.current = false
      mapa.current?.setView([lat, lon], ZOOM_DA_LISTA, { animate: false })
      return
    }
    mapa.current?.panTo([lat, lon], {
      animate: !window.matchMedia('(prefers-reduced-motion: reduce)').matches,
    })
  }, [selecionada])

  return <div ref={div} className="mapa" role="group" aria-label="Mapa de João Pessoa" />
}
