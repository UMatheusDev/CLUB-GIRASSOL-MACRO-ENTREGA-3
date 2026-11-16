import type { ReactNode } from 'react'

import { CloseIcon } from './icons'

type Tone = 'success' | 'error' | 'info'

const ESTILOS: Record<Tone, string> = {
  success: 'border-emerald-200 bg-emerald-50 text-emerald-900',
  error: 'border-rose-200 bg-rose-50 text-rose-900',
  info: 'border-cream-300 bg-cream-100 text-seed-800',
}

interface AlertProps {
  tone?: Tone
  title?: string
  children: ReactNode
  onClose?: () => void
}

export default function Alert({
  tone = 'info',
  title,
  children,
  onClose,
}: AlertProps) {
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      className={[
        'flex items-start justify-between gap-3 rounded-xl border px-4 py-3 text-sm',
        ESTILOS[tone],
      ].join(' ')}
    >
      <div>
        {title ? <p className="font-medium">{title}</p> : null}
        <div className={title ? 'mt-0.5 text-xs leading-relaxed' : 'leading-relaxed'}>
          {children}
        </div>
      </div>
      {onClose ? (
        <button
          type="button"
          onClick={onClose}
          aria-label="Fechar aviso"
          className="rounded-full p-1 opacity-60 transition-opacity hover:opacity-100"
        >
          <CloseIcon className="h-3.5 w-3.5" />
        </button>
      ) : null}
    </div>
  )
}
