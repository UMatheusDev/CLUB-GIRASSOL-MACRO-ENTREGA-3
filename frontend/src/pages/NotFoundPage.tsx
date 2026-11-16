import { Link } from 'react-router-dom'
import SunflowerMark from '../components/SunflowerMark'

export default function NotFoundPage() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col items-center px-5 py-24 text-center sm:px-8">
      <SunflowerMark className="h-16 w-16 opacity-80" />
      <h1 className="mt-6 font-display text-3xl text-seed-800">
        Esta página ainda não floresceu
      </h1>
      <p className="mt-3 max-w-md text-sm leading-relaxed text-ink-700">
        O endereço acessado não existe nesta versão do Club Girassol. Volte ao
        início para continuar navegando.
      </p>
      <Link
        to="/"
        className="mt-8 rounded-full bg-seed-800 px-6 py-2.5 text-sm text-cream-50 transition-colors hover:bg-seed-700"
      >
        Voltar ao início
      </Link>
    </div>
  )
}
