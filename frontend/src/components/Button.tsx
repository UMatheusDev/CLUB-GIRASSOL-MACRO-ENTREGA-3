import type { ButtonHTMLAttributes } from 'react'

const VARIANTS = {
  primary:
    'bg-seed-800 text-cream-50 hover:bg-seed-700 focus-visible:outline-seed-800',
  secondary:
    'border border-cream-300 bg-white text-seed-700 hover:border-petal-400 hover:text-seed-800 focus-visible:outline-petal-500',
  ghost:
    'text-seed-600 hover:bg-cream-100 hover:text-seed-800 focus-visible:outline-cream-300',
  danger:
    'bg-danger-600 text-white hover:bg-danger-700 focus-visible:outline-danger-600',
} as const

type Variant = keyof typeof VARIANTS

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  fullWidth?: boolean
}

export default function Button({
  variant = 'primary',
  fullWidth = false,
  className = '',
  type = 'button',
  ...props
}: ButtonProps) {
  const classes = [
    'inline-flex items-center justify-center gap-2 rounded-full px-5 py-2.5 text-sm font-medium transition-colors',
    'focus-visible:outline-2 focus-visible:outline-offset-2',
    'disabled:cursor-not-allowed disabled:opacity-50',
    VARIANTS[variant],
    fullWidth ? 'w-full' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  return <button type={type} className={classes} {...props} />
}
