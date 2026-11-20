import { useState } from 'react'
import type { ComponentType } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'

import SunflowerMark from '../components/SunflowerMark'
import {
  CloseIcon,
  DashboardIcon,
  DatabaseIcon,
  LogoutIcon,
  MenuIcon,
  ReceiptIcon,
  ReportIcon,
  TagIcon,
  UsersIcon,
  type IconProps,
} from '../components/icons'
import { useAuth } from '../hooks/useAuth'

type NavItem = {
  to: string
  label: string
  icon: ComponentType<IconProps>
}

const NAV_ITEMS: NavItem[] = [
  { to: '/dashboard', label: 'Dashboard', icon: DashboardIcon },
  { to: '/consignantes', label: 'Consignantes', icon: UsersIcon },
  { to: '/pecas', label: 'Peças', icon: TagIcon },
  { to: '/vendas', label: 'Vendas', icon: ReceiptIcon },
  { to: '/relatorios', label: 'Relatórios', icon: ReportIcon },
  { to: '/backups', label: 'Backups', icon: DatabaseIcon },
]

export default function AdminLayout() {
  const { pathname } = useLocation()
  const { user, signOut } = useAuth()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const currentPage =
    NAV_ITEMS.find((item) => pathname.startsWith(item.to))?.label ?? 'Painel'
  const inicial = (user?.username ?? 'A').charAt(0).toUpperCase()

  return (
    <div className="min-h-screen bg-cream-50 lg:flex">
      {sidebarOpen ? (
        <button
          type="button"
          aria-label="Fechar menu"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-30 bg-ink-900/40 backdrop-blur-sm lg:hidden"
        />
      ) : null}

      <aside
        className={[
          'fixed inset-y-0 left-0 z-40 flex w-72 flex-col bg-seed-800 text-cream-100 transition-transform duration-300',
          'lg:sticky lg:top-0 lg:h-screen lg:translate-x-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full',
        ].join(' ')}
      >
        <div className="flex items-center justify-between px-6 pt-6 pb-8">
          <NavLink
            to="/dashboard"
            onClick={() => setSidebarOpen(false)}
            className="flex items-center gap-3"
          >
            <SunflowerMark className="h-10 w-10" />
            <span className="leading-tight">
              <span className="block font-display text-base tracking-[0.18em] uppercase">
                Club Girassol
              </span>
              <span className="block text-[0.62rem] tracking-[0.22em] text-petal-300 uppercase">
                Gestão &amp; Consignação
              </span>
            </span>
          </NavLink>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            aria-label="Fechar menu"
            className="rounded-full p-1.5 text-cream-100/70 hover:bg-white/10 lg:hidden"
          >
            <CloseIcon className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 px-4" aria-label="Menu principal">
          <p className="px-3 pb-2 text-[0.6rem] tracking-[0.24em] text-cream-100/40 uppercase">
            Operação
          </p>
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                [
                  'group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors',
                  isActive
                    ? 'bg-white/10 text-petal-200'
                    : 'text-cream-100/70 hover:bg-white/5 hover:text-cream-50',
                ].join(' ')
              }
            >
              {({ isActive }) => (
                <>
                  <span
                    className={[
                      'flex h-8 w-8 items-center justify-center rounded-lg transition-colors',
                      isActive
                        ? 'bg-petal-500/20 text-petal-300'
                        : 'bg-white/5 text-cream-100/60 group-hover:text-cream-50',
                    ].join(' ')}
                  >
                    <item.icon className="h-4 w-4" />
                  </span>
                  <span className="tracking-wide">{item.label}</span>
                  {isActive ? (
                    <span className="ml-auto h-1.5 w-1.5 rounded-full bg-petal-400" />
                  ) : null}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-white/10 px-6 py-5">
          <p className="font-display text-sm text-cream-100/80">
            Elegância no que já foi vivido.
          </p>
          <p className="mt-1 text-[0.62rem] tracking-[0.18em] text-cream-100/35 uppercase">
            v0.5 · fundação
          </p>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 border-b border-cream-200 bg-cream-50/90 backdrop-blur">
          <div className="flex items-center justify-between gap-4 px-5 py-3.5 sm:px-8">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setSidebarOpen(true)}
                aria-label="Abrir menu"
                className="rounded-lg border border-cream-200 bg-white p-2 text-seed-700 hover:border-petal-400 lg:hidden"
              >
                <MenuIcon className="h-4 w-4" />
              </button>
              <div className="leading-tight">
                <p className="text-[0.6rem] tracking-[0.2em] text-ink-600 uppercase">
                  Painel administrativo
                </p>
                <p className="font-display text-lg text-seed-800">{currentPage}</p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <span className="hidden rounded-full border border-cream-200 bg-white px-3 py-1 text-[0.65rem] tracking-[0.12em] text-seed-600 uppercase sm:inline">
                Ambiente local
              </span>
              <div className="flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-full bg-petal-300/70 font-display text-sm text-seed-800">
                  {inicial}
                </span>
                <span className="hidden leading-tight sm:block">
                  <span className="block text-sm text-seed-800">
                    {user?.username ?? 'Administrador'}
                  </span>
                  <span className="block text-[0.65rem] text-ink-600">
                    Administração
                  </span>
                </span>
                <button
                  type="button"
                  onClick={signOut}
                  aria-label="Sair"
                  title="Sair"
                  className="rounded-full p-2 text-seed-600 transition-colors hover:bg-cream-100 hover:text-seed-800"
                >
                  <LogoutIcon className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 px-5 py-8 sm:px-8 sm:py-10">
          <Outlet />
        </main>

        <footer className="border-t border-cream-200 px-5 py-4 text-xs text-ink-600 sm:px-8">
          Club Girassol · sistema interno de gestão
        </footer>
      </div>
    </div>
  )
}
