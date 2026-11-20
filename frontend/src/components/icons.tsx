import type { ReactNode } from 'react'

export type IconProps = {
  className?: string
}

function IconBase({
  className = 'h-5 w-5',
  children,
}: IconProps & { children: ReactNode }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className={className}
    >
      {children}
    </svg>
  )
}

export function DashboardIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <rect x="3" y="3" width="7" height="8" rx="1.6" />
      <rect x="14" y="3" width="7" height="5" rx="1.6" />
      <rect x="14" y="11" width="7" height="10" rx="1.6" />
      <rect x="3" y="14" width="7" height="7" rx="1.6" />
    </IconBase>
  )
}

export function UsersIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <circle cx="9" cy="8" r="3.2" />
      <path d="M3.5 20c.5-3.2 2.8-5 5.5-5s5 1.8 5.5 5" />
      <path d="M16 5.5a3 3 0 0 1 0 5.8" />
      <path d="M17.5 15c1.8.5 3 2.2 3.2 4.5" />
    </IconBase>
  )
}

export function TagIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="M20.6 13.3 13.4 20.5a2 2 0 0 1-2.8 0l-7-7a2 2 0 0 1-.6-1.4V4.5a1.5 1.5 0 0 1 1.5-1.5h7.6a2 2 0 0 1 1.4.6l7.1 7.1a2 2 0 0 1 0 2.6Z" />
      <circle cx="7.5" cy="7.5" r="1.4" />
    </IconBase>
  )
}

export function ReceiptIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="M6 3h12a1 1 0 0 1 1 1v17l-2.5-1.5L14 21l-2-1.5L10 21l-2.5-1.5L5 21V4a1 1 0 0 1 1-1Z" />
      <path d="M9 8h6M9 12h6M9 16h3" />
    </IconBase>
  )
}

export function MenuIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="M4 7h16M4 12h16M4 17h16" />
    </IconBase>
  )
}

export function CloseIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="M6 6l12 12M18 6 6 18" />
    </IconBase>
  )
}

export function LogoutIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <path d="M16 17l5-5-5-5M21 12H9" />
    </IconBase>
  )
}

export function SparkIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M18.4 5.6l-2.8 2.8M8.4 15.6l-2.8 2.8" />
    </IconBase>
  )
}

export function SearchIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <circle cx="11" cy="11" r="6.5" />
      <path d="m16 16 4.5 4.5" />
    </IconBase>
  )
}

export function ClockIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 7.5V12l3 2" />
    </IconBase>
  )
}

export function ImageIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <rect x="3.5" y="4.5" width="17" height="15" rx="2.5" />
      <circle cx="9" cy="10" r="1.6" />
      <path d="m5 17 4.5-4.5 3 3 2.5-2.5 4 4" />
    </IconBase>
  )
}
export function TrendIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="m3 16 5.5-5.5 3.5 3.5L21 5" />
      <path d="M15 5h6v6" />
    </IconBase>
  )
}

export function TrophyIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="M8 4h8v5a4 4 0 0 1-8 0V4Z" />
      <path d="M8 5H5v2a3 3 0 0 0 3 3M16 5h3v2a3 3 0 0 1-3 3" />
      <path d="M12 13v4M9 20h6M10 17h4l1 3H9l1-3Z" />
    </IconBase>
  )
}
export function ReportIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="M7 3.5h7.5L19 8v12.5H7a1 1 0 0 1-1-1v-15a1 1 0 0 1 1-1Z" />
      <path d="M14.5 3.5V8H19M9.5 12h6M9.5 15.5h6M9.5 19h3.5" />
    </IconBase>
  )
}

export function DatabaseIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <ellipse cx="12" cy="6" rx="7" ry="3" />
      <path d="M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6" />
      <path d="M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6" />
    </IconBase>
  )
}

export function CloudIcon({ className }: IconProps) {
  return (
    <IconBase className={className}>
      <path d="M7.5 18.5h9a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 6.4 9.6 4.5 4.5 0 0 0 7.5 18.5Z" />
      <path d="M12 12v4.5M9.8 14.3 12 12l2.2 2.3" />
    </IconBase>
  )
}