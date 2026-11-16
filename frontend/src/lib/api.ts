export type HealthResponse = {
  status: string
  service: string
  environment: string
}

const API_BASE_URL = import.meta.env.VITE_API_URL ?? ''

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/health`, { signal })

  if (!response.ok) {
    throw new Error(`Falha ao consultar a API (HTTP ${response.status})`)
  }

  return (await response.json()) as HealthResponse
}
