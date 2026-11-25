import { useEffect, useState } from 'react'

import { pecaFotoUrl, type Peca } from '../../services/pecas'
import { formatarData, formatarMoeda } from '../../utils/money'
import { diasEmEstoque } from '../../utils/pecas'
import { rotuloDesconto } from '../../utils/vendas'
import { ClockIcon, ImageIcon } from '../icons'
import StatusBadge from '../StatusBadge'

interface PecaPreviewModalProps {
  peca: Peca
  nomeConsignante: string
  onClose: () => void
  onEditar: (peca: Peca) => void
}

interface CampoProps {
  rotulo: string
  valor: string
  className?: string
}

function Campo({ rotulo, valor, className = '' }: CampoProps) {
  return (
    <div className={className}>
      <p className="text-[0.62rem] font-medium tracking-[0.12em] text-seed-600 uppercase">
        {rotulo}
      </p>
      <p className="mt-0.5 text-sm break-words text-seed-800">{valor}</p>
    </div>
  )
}

export default function PecaPreviewModal({
  peca,
  nomeConsignante,
  onClose,
  onEditar,
}: PecaPreviewModalProps) {
  const [imagemFalhou, setImagemFalhou] = useState(false)
  const urlFoto = pecaFotoUrl(peca.foto_path)
  const emPromocao = peca.em_promocao && peca.status === 'Disponivel'
  const fixa = peca.comissao_loja === 65 && peca.comissao_consignante === 35
  const rotuloComissao = fixa ? 'Fixa' : 'Variável'
  const dias = diasEmEstoque(peca)
  const mostrarDias = peca.status === 'Disponivel' && dias !== null && dias >= 1

  useEffect(() => {
    function aoPressionar(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
    }

    const overflowAnterior = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    document.addEventListener('keydown', aoPressionar)

    return () => {
      document.removeEventListener('keydown', aoPressionar)
      document.body.style.overflow = overflowAnterior
    }
  }, [onClose])

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-ink-900/60 p-0 backdrop-blur-sm sm:items-center sm:p-4"
      onClick={onClose}
      role="presentation"
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-preview-peca"
        onClick={(event) => event.stopPropagation()}
        className="max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-t-2xl border border-cream-200 bg-cream-50 shadow-2xl sm:rounded-2xl"
      >
        <div className="flex items-start justify-between gap-4 border-b border-cream-200 px-5 py-4">
          <div>
            <p className="text-[0.62rem] font-medium tracking-[0.16em] text-seed-600 uppercase">
              Visualização da peça
            </p>
            <p className="mt-1 font-mono text-sm font-semibold text-seed-700">
              {peca.codigo}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fechar visualização da peça"
            className="inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full border border-cream-300 bg-white text-xl leading-none text-seed-700 transition-colors hover:bg-cream-100 hover:text-seed-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-petal-500"
          >
            ×
          </button>
        </div>

        <div className="grid gap-5 p-5 md:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)]">
          <figure className="flex min-h-64 items-center justify-center overflow-hidden rounded-xl border border-cream-200 bg-cream-100 p-2 md:min-h-[24rem]">
            {urlFoto && !imagemFalhou ? (
              <img
                src={urlFoto}
                alt={`Foto da peça ${peca.codigo}`}
                onError={() => setImagemFalhou(true)}
                className="max-h-[26rem] w-full rounded-lg object-contain"
              />
            ) : (
              <div className="flex flex-col items-center gap-3 px-6 py-12 text-center text-seed-500">
                <span className="flex h-16 w-16 items-center justify-center rounded-full bg-cream-200/70">
                  <ImageIcon className="h-7 w-7" />
                </span>
                <p className="text-sm font-medium text-seed-700">Sem foto</p>
                <p className="max-w-56 text-xs leading-relaxed text-ink-600">
                  Esta peça ainda não possui uma imagem cadastrada.
                </p>
              </div>
            )}
          </figure>

          <div className="min-w-0">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-mono text-xs font-semibold tracking-wide text-seed-700">
                {peca.codigo}
              </span>
              <StatusBadge status={peca.status} />
            </div>

            <h2
              id="titulo-preview-peca"
              className="mt-2 font-display text-2xl leading-tight break-words text-seed-800"
            >
              {peca.descricao || 'Sem descrição'}
            </h2>

            <div className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 rounded-xl border border-cream-200 bg-white p-4">
              <Campo
                rotulo="Consignante"
                valor={nomeConsignante}
                className="col-span-2"
              />
              <Campo rotulo="Categoria" valor={peca.categoria || '—'} />
              <Campo rotulo="Marca" valor={peca.marca || '—'} />
              <Campo rotulo="Tamanho" valor={peca.tamanho || '—'} />
              <Campo rotulo="Cor" valor={peca.cor || '—'} />
              <Campo
                rotulo="Entrada"
                valor={formatarData(peca.created_at)}
              />
            </div>

            {mostrarDias ? (
              <div className="mt-3">
                <span
                  title={`Disponível há ${dias} dias`}
                  className="inline-flex items-center gap-1 rounded-full border border-petal-300/70 bg-petal-200/60 px-2.5 py-1 text-[0.68rem] font-medium whitespace-nowrap text-seed-700"
                >
                  <ClockIcon className="h-3.5 w-3.5" />
                  Parada {dias}d
                </span>
              </div>
            ) : null}

            <div className="mt-4 rounded-xl border border-cream-200 bg-white p-4">
              <p className="text-[0.62rem] font-medium tracking-[0.12em] text-seed-600 uppercase">
                Valor
              </p>
              <div className="mt-1 flex flex-wrap items-baseline gap-2">
                {emPromocao ? (
                  <span className="text-sm whitespace-nowrap text-ink-600 line-through">
                    {formatarMoeda(peca.valor_venda)}
                  </span>
                ) : null}
                <span className="font-display text-2xl whitespace-nowrap text-seed-800 tabular-nums">
                  {formatarMoeda(
                    emPromocao
                      ? peca.valor_com_desconto_centavos
                      : peca.valor_venda,
                  )}
                </span>
                {emPromocao ? (
                  <span className="inline-flex rounded-full border border-petal-300 bg-petal-200 px-2 py-0.5 text-[0.62rem] font-semibold whitespace-nowrap text-seed-800">
                    Promo {rotuloDesconto(peca)}
                  </span>
                ) : null}
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-cream-200 pt-3">
                <span
                  className="inline-flex items-center rounded-full border border-cream-300 bg-cream-100 px-2 py-0.5 text-[0.62rem] font-semibold tracking-wide text-seed-700"
                  title={`Comissão ${rotuloComissao} — Loja: ${peca.comissao_loja}% | Consignante: ${peca.comissao_consignante}%`}
                >
                  {rotuloComissao}
                </span>
                <span className="font-mono text-xs whitespace-nowrap text-ink-600 tabular-nums">
                  {peca.comissao_loja}% / {peca.comissao_consignante}%
                </span>
                <span className="text-xs text-ink-600">
                  loja / consignante
                </span>
              </div>
            </div>
          </div>
        </div>

        <div className="flex flex-col-reverse gap-2 border-t border-cream-200 bg-white/60 px-5 py-4 sm:flex-row sm:justify-end">
          <button
            type="button"
            onClick={onClose}
            className="inline-flex min-h-10 cursor-pointer items-center justify-center rounded-full border border-cream-300 bg-white px-5 text-sm font-medium text-seed-700 transition-colors hover:bg-cream-100 hover:text-seed-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-petal-500"
          >
            Fechar
          </button>
          <button
            type="button"
            onClick={() => onEditar(peca)}
            className="inline-flex min-h-10 cursor-pointer items-center justify-center rounded-full border border-petal-400 bg-petal-400 px-5 text-sm font-semibold text-seed-800 transition-colors hover:border-petal-500 hover:bg-petal-500 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-petal-600"
          >
            Editar peça
          </button>
        </div>
      </div>
    </div>
  )
}
