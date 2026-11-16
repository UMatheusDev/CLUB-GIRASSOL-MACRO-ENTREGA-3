import { useId, type InputHTMLAttributes, type Ref } from 'react'

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  hint?: string
  error?: string
  hideLabel?: boolean
  ref?: Ref<HTMLInputElement>
}

export default function Input({
  label,
  hint,
  error,
  hideLabel = false,
  id,
  className = '',
  ref,
  ...props
}: InputProps) {
  const generatedId = useId()
  const inputId = id ?? generatedId
  const describedBy = error ? `${inputId}-error` : hint ? `${inputId}-hint` : undefined

  return (
    <div className="space-y-1.5">
      <label
        htmlFor={inputId}
        className={
          hideLabel
            ? 'sr-only'
            : 'block text-xs font-medium tracking-wide text-seed-700 uppercase'
        }
      >
        {label}
      </label>
      <input
        id={inputId}
        ref={ref}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        className={[
          'w-full rounded-xl border bg-white px-4 py-2.5 text-sm text-ink-900 placeholder:text-ink-600/50',
          'transition-colors focus:border-petal-500 focus:outline-none focus:ring-2 focus:ring-petal-500/20',
          error ? 'border-rose-400' : 'border-cream-300',
          className,
        ]
          .filter(Boolean)
          .join(' ')}
        {...props}
      />
      {error ? (
        <p id={`${inputId}-error`} className="text-xs text-rose-600">
          {error}
        </p>
      ) : hint ? (
        <p id={`${inputId}-hint`} className="text-xs text-ink-600">
          {hint}
        </p>
      ) : null}
    </div>
  )
}
