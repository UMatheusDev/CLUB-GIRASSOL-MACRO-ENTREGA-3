import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { z } from 'zod'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Input from '../components/Input'
import { SparkIcon } from '../components/icons'
import { useAuth } from '../hooks/useAuth'
import { loginRequest } from '../services/auth'
import { getApiErrorMessage } from '../services/apiError'

const schema = z.object({
  username: z.string().trim().min(1, 'Informe o usuário.'),
  password: z.string().min(1, 'Informe a senha.'),
})

type FormValues = z.infer<typeof schema>

export default function LoginPage() {
  const { isAuthenticated, signIn } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [serverError, setServerError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { username: '', password: '' },
  })

  const redirectTo =
    (location.state as { from?: string } | null)?.from ?? '/dashboard'

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />
  }

  async function onSubmit(values: FormValues) {
    setSubmitting(true)
    setServerError(null)

    try {
      const sessao = await loginRequest(values.username, values.password)
      signIn(sessao.access_token, sessao.user)
      navigate(redirectTo, { replace: true })
    } catch (error) {
      setServerError(
        getApiErrorMessage(
          error,
          'Credenciais inválidas. Verifique usuário e senha.',
        ),
      )
    } finally {
      setSubmitting(false)
    }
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

      <form className="mt-7 space-y-5" onSubmit={handleSubmit(onSubmit)} noValidate>
        {serverError ? (
          <Alert tone="error" title="Não foi possível entrar">
            {serverError}
          </Alert>
        ) : null}

        <Input
          label="Usuário"
          autoComplete="username"
          placeholder="seu.usuario"
          error={errors.username?.message}
          {...register('username')}
        />
        <Input
          label="Senha"
          type="password"
          autoComplete="current-password"
          placeholder="••••••••"
          error={errors.password?.message}
          {...register('password')}
        />

        <Button type="submit" fullWidth disabled={submitting}>
          {submitting ? 'Entrando...' : 'Entrar'}
        </Button>
      </form>
    </div>
  )
}
