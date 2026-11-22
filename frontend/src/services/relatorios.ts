import { api } from './api'

export interface RelatorioPeriodo {
  data_inicio: string
  data_fim: string
}

export interface RelatorioResumo {
  total_vendas: number
  total_bruto: number
  comissao_loja: number
  valor_consignantes: number
  total_descontos: number
  ticket_medio: number
}

export interface RelatorioConsignante {
  consignante_id: number
  nome: string
  quantidade_pecas: number
  valor_a_receber: number
  desconto_concedido: number
}

export interface Relatorio {
  periodo: RelatorioPeriodo
  resumo: RelatorioResumo
  por_consignante: RelatorioConsignante[]
  por_forma_pagamento: Record<string, number>
}

interface ApiEnvelope<T> {
  status: 'success' | 'error'
  data: T
}

export interface FiltroRelatorio {
  data_inicio: string
  data_fim: string
}

export async function obterRelatorio(
  filtro: FiltroRelatorio,
  signal?: AbortSignal,
): Promise<Relatorio> {
  const response = await api.get<ApiEnvelope<Relatorio>>('/api/relatorios', {
    params: filtro,
    signal,
  })
  return response.data.data
}
