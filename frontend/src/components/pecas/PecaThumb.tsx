import { useState } from 'react'

import { pecaFotoUrl } from '../../services/pecas'
import { ImageIcon } from '../icons'

interface PecaThumbProps {
  fotoPath: string | null
  alt: string
}

export default function PecaThumb({ fotoPath, alt }: PecaThumbProps) {
  const [falhou, setFalhou] = useState(false)
  const url = pecaFotoUrl(fotoPath)

  if (!url || falhou) {
    return (
      <span className="flex h-12 w-12 items-center justify-center rounded-lg border border-cream-200 bg-cream-100 text-seed-500">
        <ImageIcon className="h-5 w-5" />
      </span>
    )
  }

  return (
    <img
      src={url}
      alt={alt}
      loading="lazy"
      onError={() => setFalhou(true)}
      className="h-12 w-12 rounded-lg border border-cream-200 object-cover"
    />
  )
}
