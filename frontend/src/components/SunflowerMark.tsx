interface SunflowerMarkProps {
  className?: string
  title?: string
}

const PETALS = Array.from({ length: 12 }, (_, index) => index * 30)

export default function SunflowerMark({ className, title }: SunflowerMarkProps) {
  return (
    <svg
      viewBox="0 0 64 64"
      role={title ? 'img' : 'presentation'}
      aria-label={title}
      aria-hidden={title ? undefined : true}
      className={className}
    >
      {title ? <title>{title}</title> : null}
      <g fill="#eebd5c">
        {PETALS.map((angle) => (
          <ellipse
            key={`outer-${angle}`}
            cx="32"
            cy="12.5"
            rx="5.4"
            ry="10"
            transform={`rotate(${angle} 32 32)`}
          />
        ))}
      </g>
      <g fill="#e0a233">
        {PETALS.map((angle) => (
          <ellipse
            key={`inner-${angle}`}
            cx="32"
            cy="17.5"
            rx="4"
            ry="7.5"
            transform={`rotate(${angle + 15} 32 32)`}
          />
        ))}
      </g>
      <circle cx="32" cy="32" r="11" fill="#553823" />
      <circle cx="32" cy="32" r="6.5" fill="#6d4a2c" />
      <circle cx="28" cy="29" r="1.4" fill="#3d2819" />
      <circle cx="35" cy="30" r="1.2" fill="#3d2819" />
      <circle cx="32" cy="35" r="1.1" fill="#3d2819" />
    </svg>
  )
}
