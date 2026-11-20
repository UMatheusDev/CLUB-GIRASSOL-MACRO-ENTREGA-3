import logo from '../assets/logo-club-girassol.png'

interface LogoGirassolProps {
  className?: string
  title?: string
}

export default function LogoGirassol({
  className,
  title = 'Club Girassol',
}: LogoGirassolProps) {
  return (
    <img
      src={logo}
      alt={title}
      width={512}
      height={515}
      draggable={false}
      className={className}
    />
  )
}
