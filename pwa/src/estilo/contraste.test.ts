import { readFileSync } from 'node:fs'

import { expect, test } from 'vitest'

const css = readFileSync('src/estilo/tokens.css', 'utf8')
const cor = (nome: string) => {
  const hex = new RegExp(`--${nome}: #([0-9a-f]{6});`).exec(css)?.[1]
  if (!hex) throw new Error(`token ${nome} não encontrado`)
  return [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
}
const luz = (nome: string) => {
  const [r = 0, g = 0, b = 0] = cor(nome).map((c) =>
    c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4,
  )
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
const contraste = (a: string, b: string) => {
  const [claro = 0, escuro = 0] = [luz(a), luz(b)].sort((x, y) => y - x)
  return (claro + 0.05) / (escuro + 0.05)
}

test.each([
  ['tinta', 'papel'],
  ['tinta', 'folha'],
  ['tinta-suave', 'papel'],
  ['tinta-suave', 'folha'],
  ['mata', 'papel'],
  ['mata', 'broto'],
  ['sobre-mata', 'mata'],
  ['sobre-mata', 'mata-funda'],
  ['ambar-tinta', 'ambar'],
  ['ambar-tinta', 'ambar-claro'],
  ['barro', 'papel'],
  ['barro', 'broto'],
])('texto %s sobre %s tem 7:1', (frente, fundo) => {
  expect(contraste(frente, fundo)).toBeGreaterThanOrEqual(7)
})

test.each([
  ['linha', 'papel'],
  ['linha', 'folha'],
  ['ambar', 'mata-funda'],
  ['ambar', 'mata'],
])('contorno %s sobre %s tem 3:1', (frente, fundo) => {
  expect(contraste(frente, fundo)).toBeGreaterThanOrEqual(3)
})
