import type { StatusPeca } from '../services/pecas'

const ESTILOS: Record<StatusPeca, string> = {
  Disponivel: 'border-emerald-200 bg-emerald-50 text-emerald-800',
  Vendida: 'border-cream-300 bg-cream-100 text-seed-700',
  Cancelada: 'border-rose-200 bg-rose-50 text-rose-800',
}

const ROTULOS: Record<StatusPeca, string> = {
  Disponivel: 'Disponível',
  Vendida: 'Vendida',
  Cancelada: 'Cancelada',
}

export default function StatusBadge({ status }: { status: StatusPeca }) {
  return (
    <span
      className={[
        'inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[0.65rem] font-medium tracking-wide',
        ESTILOS[status],
      ].join(' ')}
    >
      {ROTULOS[status]}
    </span>
  )
}
