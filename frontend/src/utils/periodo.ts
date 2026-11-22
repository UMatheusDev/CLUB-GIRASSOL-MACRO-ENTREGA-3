export function dataIsoLocal(data: Date): string {
  const local = new Date(data.getTime() - data.getTimezoneOffset() * 60000)
  return local.toISOString().slice(0, 10)
}

export function primeiroDiaMesAtual(): string {
  const hoje = new Date()
  return dataIsoLocal(new Date(hoje.getFullYear(), hoje.getMonth(), 1))
}

export function ultimoDiaMesAtual(): string {
  return dataIsoLocal(new Date())
}

export function periodoMesAnterior(): {
  inicio: string
  fim: string
} {
  const hoje = new Date()
  const inicio = new Date(hoje.getFullYear(), hoje.getMonth() - 1, 1)
  const fim = new Date(hoje.getFullYear(), hoje.getMonth(), 0)
  return { inicio: dataIsoLocal(inicio), fim: dataIsoLocal(fim) }
}

export function dataHoje(): string {
  return dataIsoLocal(new Date())
}
