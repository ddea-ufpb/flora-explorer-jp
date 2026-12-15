import { JANELA_LEITURA_MS, PRECISAO_MAX_M } from '../config'

export interface Leitura {
  latitude: number
  longitude: number
  precisao_m: number
  em: number
}

/**
 * A leitura que vale para uma foto: a mais precisa perto do disparo; sem nenhuma, a mais próxima no
 * tempo. Acima de 100 m nunca serve (o servidor recusa).
 */
export function melhorLeitura(leituras: Leitura[], disparo: number): Leitura | undefined {
  const uteis = leituras.filter((l) => l.precisao_m <= PRECISAO_MAX_M)
  const distancia = (l: Leitura) => Math.abs(l.em - disparo)
  const perto = uteis.filter((l) => distancia(l) <= JANELA_LEITURA_MS)
  return perto.length
    ? perto.reduce((a, b) => (b.precisao_m < a.precisao_m ? b : a))
    : uteis.sort((a, b) => distancia(a) - distancia(b))[0]
}
