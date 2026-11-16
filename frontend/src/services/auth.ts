import { api } from './api'
import type { AuthUser } from './session'

export interface LoginResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: AuthUser
}

interface ApiEnvelope<T> {
  status: 'success' | 'error'
  data: T
}

export async function loginRequest(
  username: string,
  password: string,
): Promise<LoginResponse> {
  const response = await api.post<ApiEnvelope<LoginResponse>>('/api/auth/login', {
    username,
    password,
  })
  return response.data.data
}
