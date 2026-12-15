import { FOTO_MAX_BYTES, LADO_MAX_PX } from '../config'

const QUALIDADES = [0.9, 0.8, 0.7, 0.55]

export function medidas(largura: number, altura: number) {
  const escala = Math.min(1, LADO_MAX_PX / Math.max(largura, altura))
  return { largura: Math.round(largura * escala), altura: Math.round(altura * escala) }
}

/** Quadro atual do vídeo em JPEG. O canvas não tem EXIF, então a foto já nasce sem ele. */
export async function fotografar(video: HTMLVideoElement): Promise<Blob> {
  const { largura, altura } = medidas(video.videoWidth, video.videoHeight)
  const contexto = largura && altura ? document.createElement('canvas').getContext('2d') : null
  if (!contexto) throw new Error('câmera sem imagem')
  const { canvas } = contexto
  canvas.width = largura
  canvas.height = altura
  contexto.drawImage(video, 0, 0, largura, altura)
  for (const qualidade of QUALIDADES) {
    const foto = await new Promise<Blob | null>((ok) => canvas.toBlob(ok, 'image/jpeg', qualidade))
    if (foto && foto.size <= FOTO_MAX_BYTES) return foto
  }
  throw new Error('foto grande demais')
}
