import { useEffect, type ReactNode } from 'react'
import { CloseIcon } from './icons'

interface ModalProps {
  open: boolean
  title: string
  onClose: () => void
  children: ReactNode
  footer?: ReactNode
  size?: 'md' | 'lg'
}

export default function Modal({
  open,
  title,
  onClose,
  children,
  footer,
  size = 'md',
}: ModalProps) {
  useEffect(() => {
    if (!open) return

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [open, onClose])

  if (!open) return null

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={title}
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink-900/40 p-4 backdrop-blur-sm"
    >
      <div
        className={[
          'w-full rounded-3xl border border-cream-200 bg-white shadow-xl',
          'max-h-[90vh] overflow-y-auto',
          size === 'lg' ? 'max-w-2xl' : 'max-w-lg',
        ].join(' ')}
      >
        <div className="flex items-center justify-between gap-4 border-b border-cream-200 px-6 py-4">
          <h2 className="font-display text-xl text-seed-800">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar"
            className="rounded-full p-1.5 text-seed-600 transition-colors hover:bg-cream-100 hover:text-seed-800"
          >
            <CloseIcon className="h-4 w-4" />
          </button>
        </div>
        <div className="px-6 py-5 text-sm text-ink-700">{children}</div>
        {footer ? (
          <div className="flex justify-end gap-3 border-t border-cream-200 px-6 py-4">
            {footer}
          </div>
        ) : null}
      </div>
    </div>
  )
}
