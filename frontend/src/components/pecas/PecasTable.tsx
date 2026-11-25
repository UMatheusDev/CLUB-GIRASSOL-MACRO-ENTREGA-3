import type { Peca } from '../../services/pecas'
import { formatarData, formatarMoeda } from '../../utils/money'
import { diasEmEstoque } from '../../utils/pecas'
import { rotuloDesconto } from '../../utils/vendas'
import { ClockIcon, TagIcon } from '../icons'
import StatusBadge from '../StatusBadge'
import PecaThumb from './PecaThumb'

interface PecasTableProps {
  pecas: Peca[]
  nomesConsignantes: Map<number, string>
  emptyMessage: string
  onPreview: (peca: Peca) => void
  onPromocao: (peca: Peca) => void
  onEditar: (peca: Peca) => void
  onExcluir: (peca: Peca) => void
}

interface PecaCardProps {
  peca: Peca
  nomeConsignante: string
  onPreview: (peca: Peca) => void
  onPromocao: (peca: Peca) => void
  onEditar: (peca: Peca) => void
  onExcluir: (peca: Peca) => void
}

const LARGURAS = ['31%', '14%', '13%', '13%', '11%', '18%']

function ComissaoResumo({ peca }: { peca: Peca }) {
  const fixa = peca.comissao_loja === 65 && peca.comissao_consignante === 35
  const rotulo = fixa ? 'Fixa' : 'Variável'

  return (
    <div
      className="flex flex-nowrap items-center gap-1 whitespace-nowrap"
      title={`Comissão ${rotulo} — Loja: ${peca.comissao_loja}% | Consignante: ${peca.comissao_consignante}%`}
    >
      <span
        className={[
          'inline-flex items-center rounded-full border px-1.5 py-0.5 text-[0.6rem] font-semibold tracking-wide',
          fixa
            ? 'border-cream-300 bg-cream-100 text-seed-700'
            : 'border-petal-300 bg-petal-200 text-seed-800',
        ].join(' ')}
      >
        {rotulo}
      </span>
      <span className="font-mono text-[0.65rem] tabular-nums text-ink-600">
        {peca.comissao_loja}% / {peca.comissao_consignante}%
      </span>
    </div>
  )
}

function PecaCard({
  peca,
  nomeConsignante,
  onPreview,
  onPromocao,
  onEditar,
  onExcluir,
}: PecaCardProps) {
  const emPromocao = peca.em_promocao && peca.status === 'Disponivel'
  const dias = diasEmEstoque(peca)
  const mostrarDias = peca.status === 'Disponivel' && dias !== null && dias >= 1
  const subtitulo =
    [peca.categoria, peca.marca].filter(Boolean).join(' · ') || '—'
  const parada = dias !== null && peca.status === 'Disponivel' && dias > 60

  return (
    <article
      className={[
        'rounded-xl border border-cream-200 bg-white p-4 shadow-sm',
        parada ? 'bg-petal-200/10' : '',
      ]
        .filter(Boolean)
        .join(' ')}
    >
      <div className="flex items-start gap-3">
        <button
          type="button"
          onClick={() => onPreview(peca)}
          title={`Visualizar peça ${peca.codigo}`}
          aria-label={`Visualizar peça ${peca.codigo}`}
          className="group shrink-0 cursor-pointer rounded-lg transition-transform duration-200 hover:scale-105 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-petal-500"
        >
          <PecaThumb
            fotoPath={peca.foto_path}
            alt={`Foto da peça ${peca.codigo}`}
          />
        </button>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-mono text-xs font-semibold tracking-wide text-seed-700">
              {peca.codigo}
            </span>
            <StatusBadge status={peca.status} />
          </div>
          <p className="mt-1 text-sm font-medium break-words text-seed-800">
            {peca.descricao || '—'}
          </p>
          <p className="mt-0.5 text-xs break-words text-ink-600">{subtitulo}</p>
        </div>
      </div>

      <div className="mt-3 grid grid-cols-2 gap-x-4 gap-y-3 border-t border-cream-100 pt-3">
        <div className="col-span-2 min-w-0">
          <p className="text-[0.6rem] font-medium tracking-[0.1em] text-seed-600 uppercase">
            Consignante
          </p>
          <p className="mt-0.5 text-sm font-medium break-words text-seed-800">
            {nomeConsignante}
          </p>
        </div>

        <div className="min-w-0">
          <p className="text-[0.6rem] font-medium tracking-[0.1em] text-seed-600 uppercase">
            Valor
          </p>
          {emPromocao ? (
            <p className="mt-0.5 text-[0.65rem] whitespace-nowrap text-ink-600 line-through">
              {formatarMoeda(peca.valor_venda)}
            </p>
          ) : null}
          <p className="mt-0.5 font-display text-lg whitespace-nowrap text-seed-800 tabular-nums">
            {formatarMoeda(
              emPromocao
                ? peca.valor_com_desconto_centavos
                : peca.valor_venda,
            )}
          </p>
          <div className="mt-1">
            <ComissaoResumo peca={peca} />
          </div>
          {emPromocao ? (
            <span className="mt-1 inline-flex rounded-full border border-petal-300 bg-petal-200 px-1.5 py-0.5 text-[0.6rem] font-semibold whitespace-nowrap text-seed-800">
              Promo {rotuloDesconto(peca)}
            </span>
          ) : null}
        </div>

        <div className="min-w-0">
          <p className="text-[0.6rem] font-medium tracking-[0.1em] text-seed-600 uppercase">
            Entrada
          </p>
          <p className="mt-0.5 text-sm whitespace-nowrap text-seed-800">
            {formatarData(peca.created_at)}
          </p>
          {mostrarDias ? (
            <span
              title={`Disponível há ${dias} dias`}
              className="mt-1.5 inline-flex items-center gap-1 rounded-full border border-petal-300/70 bg-petal-200/60 px-2 py-0.5 text-[0.6rem] font-medium whitespace-nowrap text-seed-700"
            >
              <ClockIcon className="h-3 w-3" />
              Parada {dias}d
            </span>
          ) : null}
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-2 border-t border-cream-100 pt-3">
        {peca.status === 'Disponivel' ? (
          <button
            type="button"
            title={
              peca.em_promocao
                ? `Editar promoção de ${peca.codigo}`
                : `Aplicar promoção em ${peca.codigo}`
            }
            onClick={() => onPromocao(peca)}
            className={[
              'inline-flex min-h-9 flex-1 items-center justify-center rounded-full border px-2 text-[0.68rem] font-medium whitespace-nowrap transition-colors',
              peca.em_promocao
                ? 'border-petal-300 bg-petal-200 font-semibold text-seed-800 hover:border-petal-400 hover:bg-petal-300'
                : 'border-cream-300 bg-cream-100 text-seed-700 hover:border-petal-400 hover:bg-cream-200',
            ].join(' ')}
          >
            Promoção
          </button>
        ) : null}
        <button
          type="button"
          onClick={() => onEditar(peca)}
          className="inline-flex min-h-9 flex-1 items-center justify-center rounded-full border border-cream-300 bg-white px-2 text-[0.68rem] font-medium whitespace-nowrap text-seed-700 transition-colors hover:bg-cream-100 hover:text-seed-800"
        >
          Editar
        </button>
        <button
          type="button"
          onClick={() => onExcluir(peca)}
          className="inline-flex min-h-9 flex-1 items-center justify-center rounded-full border border-danger-600/20 bg-white px-2 text-[0.68rem] font-medium whitespace-nowrap text-danger-600 transition-colors hover:bg-danger-600/10 hover:text-danger-700"
        >
          Excluir
        </button>
      </div>
    </article>
  )
}

export default function PecasTable({
  pecas,
  nomesConsignantes,
  emptyMessage,
  onPreview,
  onPromocao,
  onEditar,
  onExcluir,
}: PecasTableProps) {
  if (pecas.length === 0) {
    return (
      <p className="rounded-xl border border-dashed border-cream-300 px-4 py-8 text-center text-sm text-ink-600">
        {emptyMessage}
      </p>
    )
  }

  return (
    <>
      <div className="hidden xl:block">
        <table className="w-full table-fixed border-collapse text-left text-sm">
          <colgroup>
            {LARGURAS.map((largura, indice) => (
              <col key={indice} style={{ width: largura }} />
            ))}
          </colgroup>
          <thead>
            <tr className="border-b border-cream-200">
              <th
                scope="col"
                className="px-2 py-3 text-[0.65rem] font-semibold tracking-[0.12em] text-seed-600 uppercase xl:px-3"
              >
                Peça
              </th>
              <th
                scope="col"
                className="px-2 py-3 text-[0.65rem] font-semibold tracking-[0.12em] text-seed-600 uppercase xl:px-3"
              >
                Consignante
              </th>
              <th
                scope="col"
                className="px-2 py-3 text-[0.65rem] font-semibold tracking-[0.12em] text-seed-600 uppercase xl:px-3"
              >
                Valor
              </th>
              <th
                scope="col"
                className="px-2 py-3 text-[0.65rem] font-semibold tracking-[0.12em] text-seed-600 uppercase xl:px-3"
              >
                Entrada
              </th>
              <th
                scope="col"
                className="px-2 py-3 text-center text-[0.65rem] font-semibold tracking-[0.12em] text-seed-600 uppercase xl:px-3"
              >
                Status
              </th>
              <th
                scope="col"
                className="px-2 py-3 text-right text-[0.65rem] font-semibold tracking-[0.12em] text-seed-600 uppercase xl:px-3"
              >
                Ações
              </th>
            </tr>
          </thead>
          <tbody>
            {pecas.map((peca) => {
              const emPromocao =
                peca.em_promocao && peca.status === 'Disponivel'
              const dias = diasEmEstoque(peca)
              const mostrarDias =
                peca.status === 'Disponivel' && dias !== null && dias >= 1
              const nomeConsignante =
                nomesConsignantes.get(peca.consignante_id) ?? '—'

              return (
                <tr
                  key={peca.id}
                  className={[
                    'border-b border-cream-100 transition-colors last:border-0 hover:bg-cream-50',
                    dias !== null && peca.status === 'Disponivel' && dias > 60
                      ? 'bg-petal-200/15'
                      : '',
                  ]
                    .filter(Boolean)
                    .join(' ')}
                >
                  <td className="px-2 py-3 align-middle xl:px-3">
                    <div className="flex min-w-0 items-center gap-3">
                      <button
                        type="button"
                        onClick={() => onPreview(peca)}
                        title={`Visualizar peça ${peca.codigo}`}
                        aria-label={`Visualizar peça ${peca.codigo}`}
                        className="group shrink-0 cursor-pointer rounded-lg transition-transform duration-200 hover:scale-105 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-petal-500"
                      >
                        <PecaThumb
                          fotoPath={peca.foto_path}
                          alt={`Foto da peça ${peca.codigo}`}
                        />
                      </button>
                      <div className="min-w-0">
                        <p className="font-mono text-[0.65rem] font-medium tracking-wide text-seed-600">
                          {peca.codigo}
                        </p>
                        <p
                          className="truncate text-sm font-medium text-seed-800"
                          title={peca.descricao || undefined}
                        >
                          {peca.descricao || '—'}
                        </p>
                        <p
                          className="truncate text-xs text-ink-600"
                          title={
                            [peca.categoria, peca.marca]
                              .filter(Boolean)
                              .join(' · ') || undefined
                          }
                        >
                          {[peca.categoria, peca.marca]
                            .filter(Boolean)
                            .join(' · ') || '—'}
                        </p>
                      </div>
                    </div>
                  </td>

                  <td className="px-2 py-3 align-middle xl:px-3">
                    <p
                      className="truncate text-sm font-medium text-seed-800"
                      title={nomeConsignante}
                    >
                      {nomeConsignante}
                    </p>
                  </td>

                  <td className="px-2 py-3 align-middle xl:px-3">
                    <div className="space-y-1.5">
                      {emPromocao ? (
                        <p className="text-[0.65rem] whitespace-nowrap text-ink-600 line-through">
                          {formatarMoeda(peca.valor_venda)}
                        </p>
                      ) : null}
                      <p className="font-display text-base whitespace-nowrap text-seed-800 tabular-nums">
                        {formatarMoeda(
                          emPromocao
                            ? peca.valor_com_desconto_centavos
                            : peca.valor_venda,
                        )}
                      </p>
                      <ComissaoResumo peca={peca} />
                      {emPromocao ? (
                        <span className="inline-flex rounded-full border border-petal-300 bg-petal-200 px-1.5 py-0.5 text-[0.6rem] font-semibold whitespace-nowrap text-seed-800">
                          Promo {rotuloDesconto(peca)}
                        </span>
                      ) : null}
                    </div>
                  </td>

                  <td className="px-2 py-3 align-middle xl:px-3">
                    <div className="space-y-1.5">
                      <p className="text-sm whitespace-nowrap text-seed-800">
                        {formatarData(peca.created_at)}
                      </p>
                      {mostrarDias ? (
                        <span
                          title={`Disponível há ${dias} dias`}
                          className="inline-flex items-center gap-1 rounded-full border border-petal-300/70 bg-petal-200/60 px-2 py-0.5 text-[0.6rem] font-medium whitespace-nowrap text-seed-700"
                        >
                          <ClockIcon className="h-3 w-3" />
                          Parada {dias}d
                        </span>
                      ) : null}
                    </div>
                  </td>

                  <td className="px-2 py-3 align-middle xl:px-3">
                    <div className="flex justify-center">
                      <StatusBadge status={peca.status} />
                    </div>
                  </td>

                  <td className="px-2 py-3 align-middle xl:px-3">
                    <div className="flex flex-wrap items-center justify-end gap-1">
                      {peca.status === 'Disponivel' ? (
                        <button
                          type="button"
                          title={
                            peca.em_promocao
                              ? `Editar promoção de ${peca.codigo}`
                              : `Aplicar promoção em ${peca.codigo}`
                          }
                          onClick={() => onPromocao(peca)}
                          className={[
                            'inline-flex items-center gap-1 rounded-full border px-1.5 py-1 text-[0.62rem] font-medium whitespace-nowrap transition-colors',
                            peca.em_promocao
                              ? 'border-petal-300 bg-petal-200 font-semibold text-seed-800 hover:border-petal-400 hover:bg-petal-300'
                              : 'border-cream-300 bg-cream-100 text-seed-700 hover:border-petal-400 hover:bg-cream-200',
                          ].join(' ')}
                        >
                          <TagIcon className="h-3 w-3" />
                          Promoção
                        </button>
                      ) : null}
                      <button
                        type="button"
                        onClick={() => onEditar(peca)}
                        className="rounded-full px-1.5 py-1 text-[0.62rem] font-medium whitespace-nowrap text-seed-600 transition-colors hover:bg-cream-100 hover:text-seed-800"
                      >
                        Editar
                      </button>
                      <button
                        type="button"
                        onClick={() => onExcluir(peca)}
                        className="rounded-full px-1.5 py-1 text-[0.62rem] font-medium whitespace-nowrap text-danger-600 transition-colors hover:bg-danger-600/10 hover:text-danger-700"
                      >
                        Excluir
                      </button>
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      <div className="space-y-3 xl:hidden">
        {pecas.map((peca) => (
          <PecaCard
            key={peca.id}
            peca={peca}
            nomeConsignante={nomesConsignantes.get(peca.consignante_id) ?? '—'}
            onPreview={onPreview}
            onPromocao={onPromocao}
            onEditar={onEditar}
            onExcluir={onExcluir}
          />
        ))}
      </div>
    </>
  )
}
