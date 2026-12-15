import 'fake-indexeddb/auto'
import '@testing-library/jest-dom/vitest'

import { Blob as BlobDoNode } from 'node:buffer'

import { cleanup } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, beforeEach } from 'vitest'

import { banco } from '../armazem/banco'
import { servidor } from './servidor'

// O fetch é o do Node e só entende o FormData e o Blob do Node, não os do jsdom.
globalThis.FormData = (await new Response(new URLSearchParams()).formData())
  .constructor as typeof FormData
globalThis.Blob = BlobDoNode as unknown as typeof Blob

// O jsdom não tem object URL.
URL.createObjectURL ??= () => 'blob:teste'
URL.revokeObjectURL ??= () => undefined

beforeAll(() => servidor.listen({ onUnhandledFrame: 'error' }))
beforeEach(async () => {
  const db = await banco()
  await db.clear('capturas')
  await db.clear('chaves')
  localStorage.clear()
})
afterEach(() => {
  cleanup()
  servidor.resetHandlers()
})
afterAll(() => servidor.close())
