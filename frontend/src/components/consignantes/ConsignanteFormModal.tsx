import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
import { z } from 'zod'

import type { Consignante } from '../../services/consignantes'
import {
  atualizarConsignante,
  criarConsignante,
} from '../../services/consignantes'
import { getApiErrorMessage } from '../../services/apiError'
import { formatCpf } from '../../utils/cpf'
import Alert from '../Alert'
import Button from '../Button'
import Input from '../Input'
import Modal from '../Modal'

const schema = z.object({
  nome: z
    .string()
    .trim()
    .min(3, 'Informe ao menos 3 caracteres.')
    .max(120, 'Máximo de 120 caracteres.'),
  cpf: z
    .string()
    .trim()
    .regex(/^\d{3}\.\d{3}\.\d{3}-\d{2}$/, 'Informe o CPF no formato 000.000.000-00.'),
  telefone: z.string().trim().max(20, 'Máximo de 20 caracteres.').optional(),
  email: z
    .string()
    .trim()
    .max(120, 'Máximo de 120 caracteres.')
    .refine(
      (valor) => !valor || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(valor),
      'Informe um e-mail válido.',
    )
    .optional(),
  endereco: z.string().trim().max(255, 'Máximo de 255 caracteres.').optional(),
})

type FormValues = z.infer<typeof schema>

interface ConsignanteFormModalProps {
  consignante: Consignante | null
  onClose: () => void
  onSaved: (mensagem: string) => void
}

export default function ConsignanteFormModal({
  consignante,
  onClose,
  onSaved,
}: ConsignanteFormModalProps) {
  const [apiError, setApiError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const {
    register,
    handleSubmit,
    control,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      nome: consignante?.nome ?? '',
      cpf: consignante?.cpf ?? '',
      telefone: consignante?.telefone ?? '',
      email: consignante?.email ?? '',
      endereco: consignante?.endereco ?? '',
    },
  })

  async function onSubmit(values: FormValues) {
    setSubmitting(true)
    setApiError(null)

    const payload = {
      nome: values.nome,
      cpf: values.cpf,
      telefone: values.telefone?.trim() || null,
      email: values.email?.trim() || null,
      endereco: values.endereco?.trim() || null,
    }

    try {
      if (consignante) {
        await atualizarConsignante(consignante.id, payload)
        onSaved('Consignante atualizada com sucesso.')
      } else {
        await criarConsignante(payload)
        onSaved('Consignante cadastrada com sucesso.')
      }
    } catch (error) {
      setApiError(
        getApiErrorMessage(error, 'Não foi possível salvar a consignante.'),
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Modal
      open
      title={consignante ? 'Editar consignante' : 'Nova consignante'}
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancelar
          </Button>
          <Button type="submit" form="consignante-form" disabled={submitting}>
            {submitting ? 'Salvando...' : 'Salvar'}
          </Button>
        </>
      }
    >
      <form
        id="consignante-form"
        onSubmit={handleSubmit(onSubmit)}
        className="space-y-4"
        noValidate
      >
        {apiError ? (
          <Alert tone="error" title="Não foi possível salvar">
            {apiError}
          </Alert>
        ) : null}

        <Input
          label="Nome completo"
          placeholder="Nome da consignante"
          error={errors.nome?.message}
          {...register('nome')}
        />

        <Controller
          control={control}
          name="cpf"
          render={({ field, fieldState }) => (
            <Input
              label="CPF"
              placeholder="000.000.000-00"
              inputMode="numeric"
              autoComplete="off"
              name={field.name}
              value={field.value}
              onBlur={field.onBlur}
              ref={field.ref}
              onChange={(event) => field.onChange(formatCpf(event.target.value))}
              error={fieldState.error?.message}
            />
          )}
        />

        <div className="grid gap-4 sm:grid-cols-2">
          <Input
            label="Telefone"
            placeholder="(11) 99999-0000"
            error={errors.telefone?.message}
            {...register('telefone')}
          />
          <Input
            label="E-mail"
            type="email"
            placeholder="nome@exemplo.com"
            error={errors.email?.message}
            {...register('email')}
          />
        </div>

        <Input
          label="Endereço"
          placeholder="Rua, número, bairro"
          error={errors.endereco?.message}
          {...register('endereco')}
        />
      </form>
    </Modal>
  )
}
