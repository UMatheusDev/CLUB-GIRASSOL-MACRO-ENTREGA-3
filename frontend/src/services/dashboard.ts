import { api } from './api'

export interface PeriodoDashboard {
  mes: string
  inicio: string
  fim: string
}

export interface DestaqueDashboard {
  nome: string
  quantidade: number
}

export interface ConsignanteRanking {
  id: number
  nome: string
  quantidade: number
  valor_total: number
}

export interface FaturamentoMes {
  mes: string
  faturamento: number
}

export interface DashboardIndicadores {
  periodo: PeriodoDashboard
  consignantes_ativas: number
  total_consignantes: number
  total_pecas: number
  pecas_em_estoque: number
  pecas_vendidas_mes: number
  total_vendas_mes: number
  faturamento_mes: number
  ticket_medio_mes: number
  categoria_mais_vendida: DestaqueDashboard | null
  marca_mais_vendida: DestaqueDashboard | null
  top_consignantes: ConsignanteRanking[]
  faturamento_12_meses: FaturamentoMes[]
}

interface ApiEnvelope<T> {
  status: 'success' | 'error'
  data: T
}

export async function obterDashboard(
  signal?: AbortSignal,
): Promise<DashboardIndicadores> {
  const response = await api.get<ApiEnvelope<DashboardIndicadores>>(
    '/api/dashboard',
    { signal },
  )
  return response.data.data
}
