import { api } from './api'

export interface DriveBanco {
  nome: string
  tamanho_bytes: number
  enviado_em: string
}

export interface DriveFotos {
  total: number
  enviadas: number
  ignoradas: number
  tamanho_bytes: number
  ignorado: boolean
  motivo: string | null
}

export interface DriveStatus {
  configurado: boolean
  estado: 'pronto' | 'sincronizando' | 'sucesso' | 'erro' | 'nao_configurado'
  mensagem: string
  erro: string | null
  ultima_tentativa_em: string | null
  ultimo_sucesso_em: string | null
  banco: DriveBanco | null
  fotos: DriveFotos | null
}

interface ApiEnvelope<T> {
  status: 'success' | 'error'
  data: T
}

export async function obterStatusDrive(
  signal?: AbortSignal,
): Promise<DriveStatus> {
  const response = await api.get<ApiEnvelope<DriveStatus>>(
    '/api/google-drive/status',
    { signal },
  )
  return response.data.data
}

export interface InicioSincronizacao {
  mensagem: string
  status: DriveStatus
}

export async function sincronizarComDrive(): Promise<InicioSincronizacao> {
  const response = await api.post<ApiEnvelope<InicioSincronizacao>>(
    '/api/google-drive/sync',
  )
  return response.data.data
}
