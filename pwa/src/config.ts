export const FOTOS_MAX = 20 // QUESTIONARIO 7.2
export const LADO_MAX_PX = 2048 // A02
export const FOTO_MAX_BYTES = 3 * 1024 * 1024 // A02
export const PRECISAO_AVISO_M = 50 // A03
export const PRECISAO_MAX_M = 100 // QUESTIONARIO 3.3
export const JANELA_LEITURA_MS = 15_000 // leitura do GPS que ainda vale para o disparo
export const LEITURA_DEPOIS_MS = 5 * 60_000 // sem sinal no disparo, quanto se espera por um
export const ESPERA_GPS_MS = 20_000 // A03
export const ESPERA_ENVIO_MIN_MS = 2_000 // A04
export const ESPERA_ENVIO_MAX_MS = 5 * 60_000 // A04
// 3 MB em 5 min pedem 80 kbit/s: com prazo curto, uma rede lenta recomeçaria do zero para sempre.
export const PRAZO_ENVIO_MS = 5 * 60_000
export const PRAZO_CONSULTA_MS = 15_000
export const PRIMEIRA_CONSULTA_MS = 1_000 // QUESTIONARIO-FASE3 4.5
export const INTERVALO_CONSULTA_MS = 2_000
export const CONSULTAS_MAX = 30 // a cada 2 s: 60 s
export const ATUALIZAR_LISTA_MIN_MS = 5_000
export const ATUALIZAR_LISTA_MAX_MS = 60_000
export const CONFIANCA_ALTA = 0.9 // A05
export const ETIQUETA_SYNC = 'enviar-fila'

export const ITENS_POR_VEZ = 20 // células e espécies na lista do mapa
/** "Minhas espécies" espera o catálogo alcançar o que o aparelho já viu identificado. */
export const CATALOGO_ATRASADO_MS = 3_000
export const CATALOGO_ATRASADO_VEZES = 10
