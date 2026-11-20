import { api } from './api'

export type FormaPagamento =
  | 'Pix'
  | 'Dinheiro'
  | 'Cartao de Credito'
  | 'Credito Club'
  | 'Nao Informado'

export type StatusVenda = 'Concluida' | 'Cancelada'

export interface VendaItemPeca {
  codigo: string
  descricao: string | null
  consignante: string | null
}

export interface VendaItem {
  id: number
  peca_id: number
  valor_vendido: number
  comissao_loja: number
  comissao_consignante: number
  peca: VendaItemPeca | null
}

export interface PagamentoVenda {
  id: number
  forma_pagamento: FormaPagamento
  valor: number
}

export interface Venda {
  id: number
  identificador_grupo: string
  valor_total: number
  comissao_loja_total: number
  valor_consignantes_total: number
  status_venda: StatusVenda
  created_at: string | null
  itens: VendaItem[]
  pagamentos: PagamentoVenda[]
}

export interface NovoPagamentoPayload {
  forma_pagamento: FormaPagamento
  valor: number
}

export interface NovaVendaPayload {
  peca_ids: number[]
  pagamentos: NovoPagamentoPayload[]
}

interface ApiEnvelope<T> {
  status: 'success' | 'error'
  data: T
}

export async function listarVendas(signal?: AbortSignal): Promise<Venda[]> {
  const response = await api.get<ApiEnvelope<Venda[]>>('/api/vendas', { signal })
  return response.data.data
}

export async function realizarVenda(
  payload: NovaVendaPayload,
): Promise<Venda> {
  const response = await api.post<ApiEnvelope<Venda>>('/api/vendas', payload)
  return response.data.data
}

export async function excluirVenda(vendaId: number): Promise<void> {
  await api.delete(`/api/vendas/${vendaId}`)
}
