import type { InputHTMLAttributes } from 'react'
import type { Ref } from 'react'

import { formatarValorInput } from '../utils/money'
import Input from './Input'

export interface CurrencyInputProps
  extends Omit<
    InputHTMLAttributes<HTMLInputElement>,
    'value' | 'onChange' | 'type'
  > {
  label: string
  value: string
  onValueChange: (valor: string) => void
  error?: string
  hint?: string
  hideLabel?: boolean
  ref?: Ref<HTMLInputElement>
}

export default function CurrencyInput({
  label,
  value,
  onValueChange,
  error,
  hint,
  hideLabel,
  ref,
  ...props
}: CurrencyInputProps) {
  return (
    <Input
      label={label}
      value={value}
      onChange={(event) => onValueChange(formatarValorInput(event.target.value))}
      error={error}
      hint={hint}
      hideLabel={hideLabel}
      inputMode="numeric"
      placeholder="0,00"
      prefixo="R$"
      ref={ref}
      {...props}
    />
  )
}
