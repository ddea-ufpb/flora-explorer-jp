import { expect, test } from 'vitest'

import type { Celula } from '../api/cliente'
import { centro, faixa, lugar, maisProximo } from './geo'

test.each([
  [{ lat: -7.1195, lon: -34.8825 }, 'No Centro'],
  [{ lat: -7.119 - 3.2 / 111.32, lon: -34.882 }, '3,2 km ao sul do Centro'],
  [{ lat: -7.119 + 1 / 111.32, lon: -34.882 }, '1,0 km ao norte do Centro'],
  [{ lat: -7.119, lon: -34.8 }, '9,1 km a leste do Centro'],
  [{ lat: -7.119, lon: -34.95 }, '7,5 km a oeste do Centro'],
  [{ lat: -7.15, lon: -34.85 }, '4,9 km a sudeste do Centro'],
  [{ lat: -7.08, lon: -34.92 }, '6,0 km a noroeste do Centro'],
])('lugar em palavras: %o', (ponto, texto) => {
  expect(lugar(ponto)).toBe(texto)
})

test('o centro não conta duas vezes o vértice repetido', () => {
  const anel: [number, number][] = [
    [0, 0],
    [0, 2],
    [2, 2],
    [2, 0],
    [0, 0],
  ]
  const celula = { geometry: { type: 'Polygon', coordinates: [anel] } } as unknown as Celula
  expect(centro(celula)).toEqual({ lat: 1, lon: 1 })
})

test.each([
  [1, 'até 9'],
  [9, 'até 9'],
  [10, '10 a 49'],
  [49, '10 a 49'],
  [50, '50 ou mais'],
  [3037, '50 ou mais'],
])('%i registros ficam na faixa "%s"', (n, texto) => {
  expect(faixa(n).texto).toBe(texto)
})

test('o toque vale para a célula mais próxima, só dentro do raio', () => {
  const alvos = [
    { id: 'a', x: 0, y: 0 },
    { id: 'b', x: 30, y: 0 },
  ]
  expect(maisProximo(alvos, { x: 18, y: 0 }, 24)?.id).toBe('b')
  expect(maisProximo(alvos, { x: 10, y: 5 }, 24)?.id).toBe('a')
  expect(maisProximo(alvos, { x: 15, y: 40 }, 24)).toBeUndefined()
})
