import type { Peca } from '../services/pecas'

export const DIAS_PECA_PARADA = 60

export function diasDesde(iso: string | null): number | null {
  if (!iso) return null
  const entrada = new Date(iso)
  if (Number.isNaN(entrada.getTime())) return null

  const diferenca = Date.now() - entrada.getTime()
  return Math.floor(diferenca / (1000 * 60 * 60 * 24))
}

export function pecaEstaParada(peca: Peca): boolean {
  if (peca.status !== 'Disponivel') return false
  const dias = diasDesde(peca.created_at)
  return dias !== null && dias > DIAS_PECA_PARADA
}

export function diasEmEstoque(peca: Peca): number | null {
  return diasDesde(peca.created_at)
}
