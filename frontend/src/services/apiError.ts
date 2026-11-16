import axios from 'axios'

interface ApiErrorBody {
  status?: string
  message?: string
  msg?: string
}

export function getApiErrorStatus(error: unknown): number | undefined {
  return axios.isAxiosError(error) ? error.response?.status : undefined
}

export function getApiErrorMessage(
  error: unknown,
  fallback = 'Não foi possível concluir a operação. Tente novamente.',
): string {
  if (axios.isAxiosError<ApiErrorBody>(error)) {
    const body = error.response?.data
    if (body?.message) return body.message
    if (body?.msg) return body.msg
  }

  return fallback
}
