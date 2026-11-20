import type { HTMLAttributes } from 'react'

const TONS = {
  light: 'border-cream-200 bg-white',
  dark: 'border-white/10 bg-seed-800 text-cream-100',
} as const

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  tone?: keyof typeof TONS
}

export default function Card({
  tone = 'light',
  className = '',
  children,
  ...props
}: CardProps) {
  return (
    <div
      className={[
        'rounded-2xl border p-6',
        'shadow-[0_18px_50px_-42px_rgba(61,40,25,0.65)]',
        TONS[tone],
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      {...props}
    >
      {children}
    </div>
  )
}
