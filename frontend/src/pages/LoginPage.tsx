import { Navigate } from 'react-router-dom'

import Button from '../components/Button'
import Input from '../components/Input'
import { SparkIcon } from '../components/icons'
import { useAuth } from '../hooks/useAuth'

export default function LoginPage() {
  const { isAuthenticated } = useAuth()

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <div className="rounded-3xl border border-cream-200 bg-white p-8 shadow-[0_24px_70px_-52px_rgba(61,40,25,0.8)] sm:p-10">
      <span className="inline-flex items-center gap-2 rounded-full bg-cream-100 px-3 py-1 text-[0.62rem] tracking-[0.18em] text-seed-600 uppercase">
        <SparkIcon className="h-3.5 w-3.5 text-petal-600" />
        Acesso restrito
      </span>

      <h1 className="mt-5 font-display text-3xl text-seed-800">
        Entrar no Club Girassol
      </h1>
      <p className="mt-2 text-sm leading-relaxed text-ink-600">
        Use as credenciais do administrador para acessar o painel de gestão.
      </p>

      <form
        className="mt-7 space-y-5"
        onSubmit={(event) => event.preventDefault()}
      >
        <Input
          label="Usuário"
          name="username"
          autoComplete="username"
          placeholder="seu.usuario"
        />
        <Input
          label="Senha"
          name="password"
          type="password"
          autoComplete="current-password"
          placeholder="••••••••"
        />

        <Button type="submit" fullWidth disabled>
          Entrar
        </Button>
      </form>

      <p className="mt-5 rounded-xl border border-dashed border-cream-300 bg-cream-50 px-4 py-3 text-xs leading-relaxed text-ink-600">
        A autenticação será conectada à API na próxima fase. Este formulário
        ainda é apenas estrutural.
      </p>
    </div>
  )
}
