function formatarCentavos(centavos: number): string {
  const inteiro = Math.floor(centavos / 100)
  const resto = String(centavos % 100).padStart(2, '0')
  return `${inteiro.toLocaleString('pt-BR')},${resto}`
}

export function formatarValorInput(texto: string): string {
  const digitos = texto.replace(/\D/g, '').slice(0, 12)
  if (!digitos) return ''
  return formatarCentavos(Number(digitos))
}

export function reaisParaCentavos(texto: string): number {
  const digitos = texto.replace(/\D/g, '')
  return digitos ? Number(digitos) : 0
}

export function centavosParaReais(centavos: number): string {
  return formatarCentavos(centavos)
}

export function formatarMoeda(centavos: number): string {
  return `R$ ${formatarCentavos(centavos)}`
}

export function formatarData(iso: string | null): string {
  if (!iso) return '—'
  const data = new Date(iso)
  if (Number.isNaN(data.getTime())) return '—'
  return data.toLocaleDateString('pt-BR')
}
