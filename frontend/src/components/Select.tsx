import type { SelectHTMLAttributes } from 'react'

export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string
  error?: string
  hideLabel?: boolean
}

export default function Select({
  label,
  error,
  hideLabel = false,
  id,
  className = '',
  children,
  ...props
}: SelectProps) {
  const selectId = id ?? props.name

  return (
    <div className="space-y-1.5">
      <label
        htmlFor={selectId}
        className={
          hideLabel
            ? 'sr-only'
            : 'block text-xs font-medium tracking-wide text-seed-700 uppercase'
        }
      >
        {label}
      </label>
      <select
        id={selectId}
        aria-invalid={error ? true : undefined}
        className={[
          'w-full rounded-xl border bg-white px-4 py-2.5 text-sm text-ink-900',
          'transition-colors focus:border-petal-500 focus:outline-none focus:ring-2 focus:ring-petal-500/20',
          error ? 'border-rose-400' : 'border-cream-300',
          className,
        ]
          .filter(Boolean)
          .join(' ')}
        {...props}
      >
        {children}
      </select>
      {error ? <p className="text-xs text-rose-600">{error}</p> : null}
    </div>
  )
}
