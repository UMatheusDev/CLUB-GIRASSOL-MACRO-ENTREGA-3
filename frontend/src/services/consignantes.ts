import { api } from './api'

export interface Consignante {
  id: number
  nome: string
  cpf: string
  telefone: string | null
  email: string | null
  endereco: string | null
  created_at: string | null
}

export interface ConsignantePayload {
  nome: string
  cpf: string
  telefone?: string | null
  email?: string | null
  endereco?: string | null
}

interface ApiEnvelope<T> {
  status: 'success' | 'error'
  data: T
}

export async function listarConsignantes(
  busca?: string,
  signal?: AbortSignal,
): Promise<Consignante[]> {
  const response = await api.get<ApiEnvelope<Consignante[]>>('/api/consignantes', {
    params: busca ? { search: busca } : undefined,
    signal,
  })
  return response.data.data
}

export async function criarConsignante(
  payload: ConsignantePayload,
): Promise<Consignante> {
  const response = await api.post<ApiEnvelope<Consignante>>(
    '/api/consignantes',
    payload,
  )
  return response.data.data
}

export async function atualizarConsignante(
  id: number,
  payload: ConsignantePayload,
): Promise<Consignante> {
  const response = await api.put<ApiEnvelope<Consignante>>(
    `/api/consignantes/${id}`,
    payload,
  )
  return response.data.data
}

export async function excluirConsignante(id: number): Promise<void> {
  await api.delete(`/api/consignantes/${id}`)
}
