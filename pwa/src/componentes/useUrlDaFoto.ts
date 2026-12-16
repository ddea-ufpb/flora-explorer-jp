import { useEffect, useState } from 'react'

/**
 * Endereço temporário de uma foto que ainda está no aparelho. `chave` identifica a foto: cada leitura
 * do IndexedDB devolve outro objeto com os mesmos bytes, e sem ela a imagem piscaria.
 */
export function useUrlDaFoto(
  foto: Blob | ArrayBuffer | undefined,
  chave: unknown = foto,
): string | undefined {
  const [url, setUrl] = useState<string>()
  const existe = foto !== undefined
  useEffect(() => {
    if (!foto) return
    const nova = URL.createObjectURL(
      foto instanceof Blob ? foto : new Blob([foto], { type: 'image/jpeg' }),
    )
    // O endereço é um recurso do navegador, criado e liberado junto com o efeito.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setUrl(nova)
    return () => {
      URL.revokeObjectURL(nova)
      setUrl(undefined)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chave, existe])
  return url
}
