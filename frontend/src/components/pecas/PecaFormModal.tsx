import { zodResolver } from '@hookform/resolvers/zod'
import { useEffect, useState, type ChangeEvent } from 'react'
import { Controller, useForm } from 'react-hook-form'
import { z } from 'zod'

import type { Consignante } from '../../services/consignantes'
import type { Peca } from '../../services/pecas'
import {
  atualizarPeca,
  criarPeca,
  pecaFotoUrl,
} from '../../services/pecas'
import { getApiErrorMessage } from '../../services/apiError'
import { centavosParaReais, reaisParaCentavos } from '../../utils/money'
import Alert from '../Alert'
import Button from '../Button'
import CurrencyInput from '../CurrencyInput'
import Input from '../Input'
import Modal from '../Modal'
import Select from '../Select'
import { ImageIcon } from '../icons'

const TIPOS_FOTO = ['image/jpeg', 'image/png', 'image/webp']
const TAMANHO_MAXIMO_FOTO = 10 * 1024 * 1024

const schema = z
  .object({
    consignante_id: z.string().min(1, 'Selecione a consignante.'),
    descricao: z
      .string()
      .trim()
      .min(3, 'Informe ao menos 3 caracteres.')
      .max(2000, 'Máximo de 2000 caracteres.'),
    categoria: z
      .string()
      .trim()
      .min(1, 'Informe a categoria.')
      .max(60, 'Máximo de 60 caracteres.'),
    tamanho: z
      .string()
      .trim()
      .min(1, 'Informe o tamanho.')
      .max(20, 'Máximo de 20 caracteres.'),
    valor_venda: z.string().min(1, 'Informe o valor de venda.'),
    marca: z.string().trim().max(60, 'Máximo de 60 caracteres.').optional(),
    cor: z.string().trim().max(40, 'Máximo de 40 caracteres.').optional(),
    comissao_loja: z.string().optional(),
    comissao_consignante: z.string().optional(),
  })
  .superRefine((dados, ctx) => {
    if (reaisParaCentavos(dados.valor_venda) <= 0) {
      ctx.addIssue({
        code: 'custom',
        path: ['valor_venda'],
        message: 'O valor deve ser maior que zero.',
      })
    }

    const loja = (dados.comissao_loja ?? '').trim()
    const consignante = (dados.comissao_consignante ?? '').trim()

    if (!loja && !consignante) return

    if (!loja || !consignante) {
      ctx.addIssue({
        code: 'custom',
        path: [loja ? 'comissao_consignante' : 'comissao_loja'],
        message: 'Preencha as duas comissões ou deixe ambas em branco.',
      })
      return
    }

    const percentualLoja = Number(loja)
    const percentualConsignante = Number(consignante)

    if (
      !Number.isInteger(percentualLoja) ||
      percentualLoja < 0 ||
      percentualLoja > 100
    ) {
      ctx.addIssue({
        code: 'custom',
        path: ['comissao_loja'],
        message: 'Percentual inteiro entre 0 e 100.',
      })
    }
    if (
      !Number.isInteger(percentualConsignante) ||
      percentualConsignante < 0 ||
      percentualConsignante > 100
    ) {
      ctx.addIssue({
        code: 'custom',
        path: ['comissao_consignante'],
        message: 'Percentual inteiro entre 0 e 100.',
      })
    }
    if (percentualLoja + percentualConsignante !== 100) {
      ctx.addIssue({
        code: 'custom',
        path: ['comissao_consignante'],
        message: 'A soma das comissões deve ser 100% (RN-02).',
      })
    }
  })

type FormValues = z.infer<typeof schema>

interface PecaFormModalProps {
  peca: Peca | null
  consignantes: Consignante[]
  onClose: () => void
  onSaved: (mensagem: string) => void
}

export default function PecaFormModal({
  peca,
  consignantes,
  onClose,
  onSaved,
}: PecaFormModalProps) {
  const [apiError, setApiError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [foto, setFoto] = useState<File | null>(null)
  const [fotoErro, setFotoErro] = useState<string | null>(null)
  const [preview, setPreview] = useState<string | null>(() =>
    peca ? pecaFotoUrl(peca.foto_path) : null,
  )

  const {
    register,
    handleSubmit,
    control,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      consignante_id: peca ? String(peca.consignante_id) : '',
      descricao: peca?.descricao ?? '',
      categoria: peca?.categoria ?? '',
      tamanho: peca?.tamanho ?? '',
      valor_venda: peca ? centavosParaReais(peca.valor_venda) : '',
      marca: peca?.marca ?? '',
      cor: peca?.cor ?? '',
      comissao_loja: peca ? String(peca.comissao_loja) : '',
      comissao_consignante: peca ? String(peca.comissao_consignante) : '',
    },
  })

  useEffect(() => {
    return () => {
      if (preview?.startsWith('blob:')) URL.revokeObjectURL(preview)
    }
  }, [preview])

  function selecionarFoto(event: ChangeEvent<HTMLInputElement>) {
    const arquivo = event.target.files?.[0]
    if (!arquivo) return

    if (!TIPOS_FOTO.includes(arquivo.type)) {
      setFotoErro('Use uma imagem JPG, PNG ou WEBP.')
      event.target.value = ''
      return
    }
    if (arquivo.size > TAMANHO_MAXIMO_FOTO) {
      setFotoErro('A imagem deve ter no máximo 10 MB.')
      event.target.value = ''
      return
    }

    setFotoErro(null)
    setFoto(arquivo)
    setPreview(URL.createObjectURL(arquivo))
  }

  async function onSubmit(values: FormValues) {
    setSubmitting(true)
    setApiError(null)

    const formData = new FormData()
    formData.append('consignante_id', values.consignante_id)
    formData.append('descricao', values.descricao)
    formData.append('categoria', values.categoria)
    formData.append('tamanho', values.tamanho)
    formData.append('valor_venda', String(reaisParaCentavos(values.valor_venda)))
    formData.append('marca', values.marca?.trim() ?? '')
    formData.append('cor', values.cor?.trim() ?? '')

    const loja = values.comissao_loja?.trim() ?? ''
    const consignante = values.comissao_consignante?.trim() ?? ''
    if (loja && consignante) {
      formData.append('comissao_loja', loja)
      formData.append('comissao_consignante', consignante)
    }
    if (foto) {
      formData.append('foto', foto)
    }

    try {
      if (peca) {
        await atualizarPeca(peca.id, formData)
        onSaved(`Peça ${peca.codigo} atualizada com sucesso.`)
      } else {
        const criada = await criarPeca(formData)
        onSaved(`Peça ${criada.codigo} cadastrada com sucesso.`)
      }
    } catch (error) {
      setApiError(getApiErrorMessage(error, 'Não foi possível salvar a peça.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Modal
      open
      size="lg"
      title={peca ? `Editar peça ${peca.codigo}` : 'Nova peça'}
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancelar
          </Button>
          <Button type="submit" form="peca-form" disabled={submitting}>
            {submitting ? 'Salvando...' : 'Salvar peça'}
          </Button>
        </>
      }
    >
      <form
        id="peca-form"
        onSubmit={handleSubmit(onSubmit)}
        className="space-y-4"
        noValidate
      >
        {apiError ? (
          <Alert tone="error" title="Não foi possível salvar">
            {apiError}
          </Alert>
        ) : null}

        {peca ? (
          <div className="flex items-center justify-between rounded-xl border border-cream-200 bg-cream-50 px-4 py-2.5 text-xs">
            <span className="text-ink-600">Código da peça</span>
            <span className="font-mono text-sm text-seed-800">{peca.codigo}</span>
          </div>
        ) : (
          <p className="text-xs text-ink-600">
            O código <span className="font-mono">CG-####</span> será gerado
            automaticamente ao salvar.
          </p>
        )}

        <Select
          label="Consignante"
          error={errors.consignante_id?.message}
          {...register('consignante_id')}
        >
          <option value="">Selecione a consignante...</option>
          {consignantes.map((consignante) => (
            <option key={consignante.id} value={consignante.id}>
              {consignante.nome} · {consignante.cpf}
            </option>
          ))}
        </Select>

        <Input
          label="Descrição"
          placeholder="Vestido floral midi, manga curta..."
          error={errors.descricao?.message}
          {...register('descricao')}
        />

        <div className="grid gap-4 sm:grid-cols-3">
          <Input
            label="Categoria"
            placeholder="Vestido"
            error={errors.categoria?.message}
            {...register('categoria')}
          />
          <Input
            label="Tamanho"
            placeholder="M"
            error={errors.tamanho?.message}
            {...register('tamanho')}
          />
          <Input
            label="Cor"
            placeholder="Azul"
            error={errors.cor?.message}
            {...register('cor')}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <Input
            label="Marca (opcional)"
            placeholder="Levis"
            error={errors.marca?.message}
            {...register('marca')}
          />
          <Controller
            control={control}
            name="valor_venda"
            render={({ field, fieldState }) => (
              <CurrencyInput
                label="Valor de venda"
                hint="Digite em reais, ex.: 50,00"
                value={field.value}
                onValueChange={field.onChange}
                onBlur={field.onBlur}
                name={field.name}
                ref={field.ref}
                error={fieldState.error?.message}
              />
            )}
          />
        </div>

        <fieldset className="rounded-xl border border-cream-200 p-4">
          <legend className="px-1 text-xs font-medium tracking-wide text-seed-700 uppercase">
            Comissões
          </legend>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Comissão da loja (%)"
              type="number"
              inputMode="numeric"
              min={0}
              max={100}
              step={1}
              placeholder="65"
              error={errors.comissao_loja?.message}
              {...register('comissao_loja')}
            />
            <Input
              label="Comissão da consignante (%)"
              type="number"
              inputMode="numeric"
              min={0}
              max={100}
              step={1}
              placeholder="35"
              error={errors.comissao_consignante?.message}
              {...register('comissao_consignante')}
            />
          </div>
          <p className="mt-3 text-xs text-ink-600">
            Deixe ambas em branco para usar o padrão da loja (65% / 35%). Se
            preencher, a soma deve ser exatamente 100%.
          </p>
        </fieldset>

        <div>
          <p className="mb-2 text-xs font-medium tracking-wide text-seed-700 uppercase">
            Foto (opcional)
          </p>
          <div className="flex flex-wrap items-center gap-4">
            {preview ? (
              <img
                src={preview}
                alt="Prévia da foto da peça"
                className="h-20 w-20 rounded-xl border border-cream-200 object-cover"
              />
            ) : (
              <span className="flex h-20 w-20 items-center justify-center rounded-xl border border-dashed border-cream-300 bg-cream-50 text-seed-500">
                <ImageIcon className="h-6 w-6" />
              </span>
            )}

            <div>
              <label
                htmlFor="peca-foto"
                className="inline-flex cursor-pointer items-center rounded-full border border-cream-300 bg-white px-4 py-2 text-sm text-seed-700 transition-colors hover:border-petal-400"
              >
                Selecionar imagem
              </label>
              <input
                id="peca-foto"
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={selecionarFoto}
                className="sr-only"
              />
              <p className="mt-2 max-w-xs text-xs leading-relaxed text-ink-600">
                JPG, PNG ou WEBP, até 10 MB. A imagem é otimizada e convertida
                para WebP (largura máxima 1080px).
              </p>
            </div>
          </div>
          {fotoErro ? (
            <p className="mt-2 text-xs text-rose-600">{fotoErro}</p>
          ) : null}
        </div>
      </form>
    </Modal>
  )
}
