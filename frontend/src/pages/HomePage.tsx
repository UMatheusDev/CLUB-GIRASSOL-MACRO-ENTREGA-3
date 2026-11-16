import { useEffect, useState } from 'react'
import SunflowerMark from '../components/SunflowerMark'
import { getHealth, type HealthResponse } from '../lib/api'

type ApiState =
  | { kind: 'checking' }
  | { kind: 'online'; data: HealthResponse }
  | { kind: 'offline'; message: string }

const NEXT_MODULES = [
  {
    title: 'Consignação',
    description: 'Entrada, controle e devolução de peças de consignantes.',
  },
  {
    title: 'Produtos',
    description: 'Cadastro de roupas e acessórios com fotos e etiquetas.',
  },
  {
    title: 'Vendas',
    description: 'Registro de vendas, comissões e repasses.',
  },
  {
    title: 'Clientes',
    description: 'Consignantes, compradores e histórico de relacionamento.',
  },
]

export default function HomePage() {
  const [apiState, setApiState] = useState<ApiState>({ kind: 'checking' })

  useEffect(() => {
    const controller = new AbortController()

    getHealth(controller.signal)
      .then((data) => setApiState({ kind: 'online', data }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        setApiState({
          kind: 'offline',
          message: error instanceof Error ? error.message : 'Erro desconhecido',
        })
      })

    return () => controller.abort()
  }, [])

  return (
    <div className="mx-auto w-full max-w-6xl px-5 py-12 sm:px-8 sm:py-16">
      <section className="grid items-center gap-10 lg:grid-cols-[1.15fr_0.85fr]">
        <div>
          <span className="inline-flex items-center gap-2 rounded-full border border-cream-200 bg-white px-4 py-1.5 text-xs tracking-[0.18em] text-seed-600 uppercase">
            Nova versão em construção
          </span>

          <h1 className="mt-6 font-display text-4xl leading-tight text-seed-800 sm:text-5xl">
            Curadoria, consignação e cuidado em cada peça.
          </h1>

          <p className="mt-5 max-w-xl text-base leading-relaxed text-ink-700">
            O Club Girassol está sendo reconstruído para tornar a rotina do
            brechó mais simples e organizada. Esta é a base visual provisória do
            novo sistema: o início de uma casa nova, ainda sem os módulos
            comerciais.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            <span className="rounded-full bg-seed-800 px-4 py-2 text-sm text-cream-50">
              Fundação técnica concluída
            </span>
            <span className="rounded-full border border-petal-400 px-4 py-2 text-sm text-seed-700">
              Módulos em breve
            </span>
          </div>
        </div>

        <div className="relative overflow-hidden rounded-3xl border border-cream-200 bg-white p-8 shadow-[0_20px_60px_-40px_rgba(85,56,35,0.55)]">
          <div className="absolute -top-16 -right-16 h-48 w-48 rounded-full bg-petal-300/30 blur-2xl" />
          <SunflowerMark className="relative h-20 w-20" />

          <h2 className="relative mt-6 font-display text-xl text-seed-800">
            Status do ambiente
          </h2>
          <p className="relative mt-2 text-sm leading-relaxed text-ink-700">
            Verificação em tempo real da comunicação entre o frontend e a API.
          </p>

          <div className="relative mt-6 rounded-2xl border border-cream-200 bg-cream-50 p-4">
            <ApiStatus state={apiState} />
          </div>
        </div>
      </section>

      <section className="mt-16">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <h2 className="font-display text-2xl text-seed-800">
            Próximos módulos
          </h2>
          <p className="text-xs tracking-[0.16em] text-seed-600 uppercase">
            Planejamento · aguardando aprovação
          </p>
        </div>

        <ul className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {NEXT_MODULES.map((module) => (
            <li
              key={module.title}
              className="group rounded-2xl border border-cream-200 bg-white p-5 transition-colors hover:border-petal-400"
            >
              <div className="flex items-start justify-between gap-3">
                <h3 className="font-display text-lg text-seed-800">
                  {module.title}
                </h3>
                <span className="rounded-full bg-cream-100 px-2 py-0.5 text-[0.62rem] tracking-[0.14em] text-seed-600 uppercase">
                  em breve
                </span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-ink-700">
                {module.description}
              </p>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}

function ApiStatus({ state }: { state: ApiState }) {
  if (state.kind === 'checking') {
    return (
      <p className="flex items-center gap-2 text-sm text-seed-600">
        <span className="h-2 w-2 animate-pulse rounded-full bg-petal-500" />
        Verificando conexão com a API...
      </p>
    )
  }

  if (state.kind === 'offline') {
    return (
      <div className="text-sm">
        <p className="flex items-center gap-2 font-medium text-seed-800">
          <span className="h-2 w-2 rounded-full bg-rose-500" />
          API indisponível
        </p>
        <p className="mt-1 text-xs text-ink-700">{state.message}</p>
        <p className="mt-2 text-xs text-seed-600">
          Inicie o backend em http://127.0.0.1:5050
        </p>
      </div>
    )
  }

  return (
    <div className="text-sm">
      <p className="flex items-center gap-2 font-medium text-seed-800">
        <span className="h-2 w-2 rounded-full bg-emerald-500" />
        API conectada
      </p>
      <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-ink-700">
        <dt className="text-seed-600">Serviço</dt>
        <dd className="text-right font-medium">{state.data.service}</dd>
        <dt className="text-seed-600">Status</dt>
        <dd className="text-right font-medium">{state.data.status}</dd>
        <dt className="text-seed-600">Ambiente</dt>
        <dd className="text-right font-medium">{state.data.environment}</dd>
      </dl>
    </div>
  )
}
