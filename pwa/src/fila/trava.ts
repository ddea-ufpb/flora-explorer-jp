const correntes = new Map<string, Promise<unknown>>()

/** Uma tarefa por vez com este nome, entre todas as abas e o service worker. */
export function comTrava<T>(nome: string, tarefa: () => Promise<T>): Promise<T> {
  if (navigator.locks) return navigator.locks.request(nome, tarefa) as Promise<T>
  const vez = (correntes.get(nome) ?? Promise.resolve()).then(tarefa, tarefa)
  correntes.set(
    nome,
    vez.catch(() => undefined),
  )
  return vez
}
