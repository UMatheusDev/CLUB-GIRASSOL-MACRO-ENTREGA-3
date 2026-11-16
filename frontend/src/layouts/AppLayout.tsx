import { Link, Outlet } from 'react-router-dom'
import SunflowerMark from '../components/SunflowerMark'

export default function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-10 border-b border-cream-200 bg-cream-50/90 backdrop-blur">
        <div className="mx-auto flex w-full max-w-6xl items-center justify-between gap-4 px-5 py-4 sm:px-8">
          <Link to="/" className="group flex items-center gap-3">
            <SunflowerMark className="h-10 w-10 transition-transform duration-500 group-hover:rotate-12" />
            <span className="leading-tight">
              <span className="block font-display text-lg tracking-[0.18em] text-seed-800 uppercase">
                Club Girassol
              </span>
              <span className="block text-[0.68rem] tracking-[0.22em] text-seed-600 uppercase">
                Brechó &amp; Consignação
              </span>
            </span>
          </Link>

          <nav className="flex items-center gap-6 text-sm">
            <Link
              to="/"
              className="text-seed-700 transition-colors hover:text-petal-600"
            >
              Início
            </Link>
            <span className="hidden rounded-full border border-cream-200 bg-white px-3 py-1 text-xs tracking-wide text-seed-600 sm:inline">
              v0.1 · fundação
            </span>
          </nav>
        </div>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-cream-200 bg-cream-100/60">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-2 px-5 py-6 text-xs text-seed-600 sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <span>Club Girassol · sistema interno de gestão</span>
          <span>Elegância no que já foi vivido.</span>
        </div>
      </footer>
    </div>
  )
}
