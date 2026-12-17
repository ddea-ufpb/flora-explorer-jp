// Ícones próprios, traço único de 2 px em 24 × 24. Sempre ao lado de texto ou num botão com nome.
const TRACOS = {
  camera: 'M4 8h3l2-3h6l2 3h3v11H4zM12 17a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z',
  voltar: 'M15 5l-7 7 7 7',
  fechar: 'M6 6l12 12M18 6L6 18',
  avancar: 'M9 5l7 7-7 7',
  aparelho: 'M7 3h10v18H7zM11 18h2',
  enviar: 'M12 19V5M6 11l6-6 6 6',
  certo: 'M5 13l4 4L19 7',
  alerta: 'M12 4l9 16H3zM12 10v5M12 17.5v.5',
  folha: 'M5 19C5 9 11 4 20 4c0 9-5 15-13 13M5 21c1-5 4-9 9-11',
  relogio: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2',
  duvida: 'M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2M12 17.5v.5M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z',
  local: 'M12 21c5-6 7-9 7-12a7 7 0 1 0-14 0c0 3 2 6 7 12zM12 11.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z',
  catalogo: 'M5 4h12a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2zM5 18a2 2 0 0 1 2-2h12M9 8h6',
  mapa: 'M9 5L3 7v13l6-2 6 2 6-2V5l-6 2zM9 5v13M15 7v13',
  globo: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18',
  lanterna: 'M8 3h8v3l-2 3v12h-4V9L8 6zM12 13v2',
} as const

export type NomeIcone = keyof typeof TRACOS

export function Icone({ nome, tamanho = 24 }: { nome: NomeIcone; tamanho?: number }) {
  return (
    <svg
      width={tamanho}
      height={tamanho}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={TRACOS[nome]} />
    </svg>
  )
}
