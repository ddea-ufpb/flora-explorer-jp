const DATA = new Intl.DateTimeFormat('pt-BR', {
  day: 'numeric',
  month: 'long',
  hour: '2-digit',
  minute: '2-digit',
})
const HORA = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' })

export const dataHora = (iso: string) => DATA.format(new Date(iso))
export const hora = (ms: number) => HORA.format(new Date(ms))
/** Os nomes populares do catálogo vêm em minúsculas. */
export const capitular = (nome: string) => nome.charAt(0).toLocaleUpperCase('pt-BR') + nome.slice(1)

const DIA = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' })
const NUMERO = new Intl.NumberFormat('pt-BR')

export const dia = (iso: string) => DIA.format(new Date(iso))
export const numero = (n: number) => NUMERO.format(n)
export const contar = (n: number, um: string, varios: string) => `${numero(n)} ${n === 1 ? um : varios}`
