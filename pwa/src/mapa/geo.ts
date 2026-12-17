import type { Celula } from '../api/cliente'

/** Praça Vidal de Negreiros (Ponto de Cem Réis), aproximado. */
const CENTRO = { lat: -7.119, lon: -34.882 }
const KM_POR_GRAU = 111.32
const DIRECOES = [
  'ao norte',
  'a nordeste',
  'a leste',
  'a sudeste',
  'ao sul',
  'a sudoeste',
  'a oeste',
  'a noroeste',
]
const KM = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })

export interface Ponto {
  lat: number
  lon: number
}

/** Centro da célula. O primeiro vértice do anel se repete no fim. */
export function centro({ geometry }: Celula): Ponto {
  const anel = geometry.coordinates[0]?.slice(0, -1) ?? []
  const soma = anel.reduce((s, [lon, lat]) => ({ lat: s.lat + lat, lon: s.lon + lon }), { lat: 0, lon: 0 })
  return { lat: soma.lat / anel.length, lon: soma.lon / anel.length }
}

/** O lugar em palavras: "3,2 km ao sul do Centro". */
export function lugar({ lat, lon }: Ponto): string {
  const norte = (lat - CENTRO.lat) * KM_POR_GRAU
  const leste = (lon - CENTRO.lon) * KM_POR_GRAU * Math.cos((CENTRO.lat * Math.PI) / 180)
  const km = Math.hypot(norte, leste)
  if (km < 0.3) return 'No Centro'
  const oitavo = Math.round(Math.atan2(leste, norte) / (Math.PI / 4))
  return `${KM.format(km)} km ${DIRECOES[(oitavo + 8) % 8]} do Centro`
}

/** Faixas de registros. A legenda mostra o texto e o tamanho; a cor é a mesma. */
export const FAIXAS = [
  { de: 1, texto: 'até 9', raio: 7 },
  { de: 10, texto: '10 a 49', raio: 11 },
  { de: 50, texto: '50 ou mais', raio: 16 },
] as const

export const faixa = (registros: number) =>
  FAIXAS.findLast((f) => registros >= f.de) ?? FAIXAS[0]

/** O alvo mais perto do toque, dentro do raio (px). */
export function maisProximo<T extends { x: number; y: number }>(
  alvos: T[],
  toque: { x: number; y: number },
  raio: number,
): T | undefined {
  let melhor: T | undefined
  let menor = raio
  for (const alvo of alvos) {
    const d = Math.hypot(alvo.x - toque.x, alvo.y - toque.y)
    if (d <= menor) {
      menor = d
      melhor = alvo
    }
  }
  return melhor
}
