import { Outlet } from 'react-router-dom'

import LogoGirassol from '../components/LogoGirassol'
import NightSceneBacklit from '../components/login/NightSceneBacklit'

const DESTAQUES = [
  'Consignação organizada por peça e consignante',
  'Vendas com comissões calculadas em centavos',
  'Fotos otimizadas para backup leve e seguro',
]

export default function AuthLayout() {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
      <aside className="relative hidden flex-col justify-between overflow-hidden bg-seed-800 px-12 py-12 text-cream-100 lg:flex">
        <div className="pointer-events-none absolute inset-0 z-0">
          <NightSceneBacklit
            background="transparent"
            blossomColor="#E9B03A"
            style={{ width: '100%', height: '100%' }}
          />
        </div>
        <div className="pointer-events-none absolute inset-0 z-[1] bg-gradient-to-r from-seed-800/95 via-seed-800/55 to-seed-800/85" />

        <div className="relative z-10 flex items-center gap-3">
          <LogoGirassol className="h-20 w-20 rounded-full ring-1 ring-petal-300/30 drop-shadow-[0_10px_30px_-12px_rgba(0,0,0,0.75)]" />
          <span className="leading-tight">
            <span className="block font-display text-lg tracking-[0.2em] uppercase">
              Club Girassol
            </span>
            <span className="block text-[0.64rem] tracking-[0.24em] text-petal-300 uppercase">
              Brechó &amp; Consignação
            </span>
          </span>
        </div>

        <div className="relative z-10 max-w-md">
          <p className="text-[0.68rem] tracking-[0.24em] text-petal-300 uppercase">
            Sistema interno
          </p>
          <h2 className="mt-4 font-display text-4xl leading-tight text-cream-50">
            Cuidado com cada peça, clareza em cada conta.
          </h2>
          <p className="mt-4 text-sm leading-relaxed text-cream-100/70">
            O painel do Club Girassol reúne consignantes, peças e vendas em um
            só lugar — com a elegância que o brechó merece.
          </p>

          <ul className="mt-10 space-y-3">
            {DESTAQUES.map((item) => (
              <li key={item} className="flex items-start gap-3 text-sm text-cream-100/75">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-petal-400" />
                {item}
              </li>
            ))}
          </ul>
        </div>

        <p className="relative z-10 text-[0.65rem] tracking-[0.18em] text-cream-100/35 uppercase">
          v0.5 · fundação do novo sistema
        </p>
      </aside>

      <div className="flex items-center justify-center bg-cream-50 px-5 py-12 sm:px-10">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <LogoGirassol className="h-12 w-12" />
            <span className="leading-tight">
              <span className="block font-display text-base tracking-[0.18em] text-seed-800 uppercase">
                Club Girassol
              </span>
              <span className="block text-[0.62rem] tracking-[0.2em] text-seed-600 uppercase">
                Brechó &amp; Consignação
              </span>
            </span>
          </div>

          <Outlet />

          <p className="mt-8 text-center text-[0.65rem] tracking-[0.16em] text-ink-600 uppercase">
            Acesso restrito à equipe do Club Girassol
          </p>
        </div>
      </div>
    </div>
  )
}
