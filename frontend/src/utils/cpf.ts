export function formatCpf(valor: string): string {
  const digitos = valor.replace(/\D/g, '').slice(0, 11)

  const partes = [
    digitos.slice(0, 3),
    digitos.slice(3, 6),
    digitos.slice(6, 9),
    digitos.slice(9, 11),
  ]

  let formatado = partes[0]
  if (partes[1]) formatado += `.${partes[1]}`
  if (partes[2]) formatado += `.${partes[2]}`
  if (partes[3]) formatado += `-${partes[3]}`

  return formatado
}

export const CPF_REGEX = /^\d{3}\.\d{3}\.\d{3}-\d{2}$/

export function cpfTemFormatoValido(valor: string): boolean {
  return CPF_REGEX.test(valor.trim())
}
