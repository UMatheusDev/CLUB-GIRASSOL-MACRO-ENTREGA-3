import { api } from './api'

export type StatusPeca = 'Disponivel' | 'Vendida' | 'Cancelada'

export type TipoComissao = 'fixa' | 'variavel'
export type TipoComissaoFiltro = 'todas' | TipoComissao

export interface Peca {
  id: number
  codigo: string
  consignante_id: number
  foto_path: string | null
  descricao: string | null
  categoria: string | null
  marca: string | null
  tamanho: string | null
  cor: string | null
  valor_venda: number
  status: StatusPeca
  comissao_loja: number
  comissao_consignante: number
  desconto_tipo: 'valor' | 'percentual' | null
  desconto_percentual: number | null
  desconto_centavos: number
  valor_com_desconto_centavos: number
  em_promocao: boolean
  created_at: string | null
}

export interface PromocaoPecaPayload {
  desconto_tipo: 'valor' | 'percentual' | null
  desconto_valor: number | null
}

export interface PecaFiltros {
  search?: string
  status?: StatusPeca
  consignanteId?: number
  tipoComissao?: TipoComissao
}

interface ApiEnvelope<T> {
  status: 'success' | 'error'
  data: T
}

export async function listarPecas(
  filtros: PecaFiltros = {},
  signal?: AbortSignal,
): Promise<Peca[]> {
  const params: Record<string, string | number> = {}
  if (filtros.search) params.search = filtros.search
  if (filtros.status) params.status = filtros.status
  if (filtros.consignanteId) params.consignante_id = filtros.consignanteId
  if (filtros.tipoComissao) params.tipo_comissao = filtros.tipoComissao

  const response = await api.get<ApiEnvelope<Peca[]>>('/api/pecas', {
    params: Object.keys(params).length ? params : undefined,
    signal,
  })
  return response.data.data
}

export async function criarPeca(formData: FormData): Promise<Peca> {
  const response = await api.post<ApiEnvelope<Peca>>('/api/pecas', formData)
  return response.data.data
}

export async function atualizarPeca(
  id: number,
  formData: FormData,
): Promise<Peca> {
  const response = await api.put<ApiEnvelope<Peca>>(`/api/pecas/${id}`, formData)
  return response.data.data
}

export async function aplicarPromocaoPeca(
  id: number,
  payload: PromocaoPecaPayload,
): Promise<Peca> {
  const response = await api.patch<ApiEnvelope<Peca>>(
    `/api/pecas/${id}/promocao`,
    payload,
  )
  return response.data.data
}

export async function excluirPeca(id: number): Promise<void> {
  await api.delete(`/api/pecas/${id}`)
}

export function pecaFotoUrl(fotoPath: string | null): string | null {
  if (!fotoPath) return null
  const base = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')
  return `${base}/storage/${fotoPath}`
}
