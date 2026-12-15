import { expect, test } from 'vitest'

import { medidas } from './foto'
import { melhorLeitura } from './local'

const leitura = (precisao_m: number, em: number) => ({ latitude: -7.1, longitude: -34.8, precisao_m, em })

test('vale a leitura mais precisa perto do disparo, não a mais precisa de todas', () => {
  const longe = leitura(3, 0)
  const ruim = leitura(40, 99_000)
  const boa = leitura(12, 105_000)
  expect(melhorLeitura([longe, ruim, boa], 100_000)).toBe(boa)
})

test('sem leitura perto, vale a mais próxima no tempo', () => {
  const perto = leitura(60, 130_000)
  expect(melhorLeitura([leitura(5, 10_000), perto], 100_000)).toBe(perto)
})

test('precisão acima de 100 m nunca serve', () => {
  expect(melhorLeitura([leitura(100.1, 100_000)], 100_000)).toBeUndefined()
  expect(melhorLeitura([leitura(100, 100_000)], 100_000)).toBeDefined()
})

test('a foto cabe em 2048 px e não é ampliada', () => {
  expect(medidas(4096, 3072)).toEqual({ largura: 2048, altura: 1536 })
  expect(medidas(640, 480)).toEqual({ largura: 640, altura: 480 })
})
