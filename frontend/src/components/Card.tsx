import type { HTMLAttributes } from 'react'

export default function Card({
  className = '',
  children,
  ...props
}: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={[
        'rounded-2xl border border-cream-200 bg-white p-6',
        'shadow-[0_18px_50px_-42px_rgba(61,40,25,0.65)]',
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
