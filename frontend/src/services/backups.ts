import { api } from './api'

export type TipoBackup = 'manual' | 'automatico' | 'seguranca'

export interface Backup {
  nome: string
  tamanho_bytes: number
  criado_em: string
  tipo: TipoBackup
}

export interface ResultadoRestauracao {
  backup_seguranca: Backup
  backups: Backup[]
}

interface ApiEnvelope<T> {
  status: 'success' | 'error'
  data: T
}

export async function listarBackups(signal?: AbortSignal): Promise<Backup[]> {
  const response = await api.get<ApiEnvelope<Backup[]>>('/api/backups', {
    signal,
  })
  return response.data.data
}

export async function criarBackup(): Promise<Backup> {
  const response = await api.post<ApiEnvelope<Backup>>('/api/backups')
  return response.data.data
}

export async function restaurarBackup(
  arquivo: File,
): Promise<ResultadoRestauracao> {
  const formData = new FormData()
  formData.append('arquivo', arquivo)

  const response = await api.post<ApiEnvelope<ResultadoRestauracao>>(
    '/api/backups/restore',
    formData,
  )
  return response.data.data
}
