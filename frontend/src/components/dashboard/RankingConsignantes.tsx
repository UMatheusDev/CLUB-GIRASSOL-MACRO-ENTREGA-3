import type { DashboardIndicadores } from '../../services/dashboard'
import { formatarMoeda } from '../../utils/money'
import Card from '../Card'
import { SparkIcon, TagIcon, TrophyIcon } from '../icons'

interface RankingConsignantesProps {
  indicadores: DashboardIndicadores
}

export default function RankingConsignantes({
  indicadores,
}: RankingConsignantesProps) {
  const ranking = indicadores.top_consignantes

  return (
    <Card tone="dark" className="p-0">
      <div className="flex items-center justify-between gap-3 border-b border-petal-300/20 px-5 py-4">
        <div>
          <h2 className="font-display text-lg text-cream-50">
            Top consignantes
          </h2>
          <p className="text-xs text-cream-100/70">
            Por peças vendidas no mês.
          </p>
        </div>
        <span className="rounded-full border border-petal-300/30 bg-petal-300/15 px-3 py-1 text-[0.65rem] text-petal-200">
          {indicadores.consignantes_ativas} ativa
          {indicadores.consignantes_ativas === 1 ? '' : 's'}
        </span>
      </div>

      {ranking.length === 0 ? (
        <p className="px-5 py-10 text-center text-sm text-cream-100/70">
          Nenhuma venda registrada neste mês.
        </p>
      ) : (
        <ol className="divide-y divide-petal-300/15">
          {ranking.map((consignante, indice) => (
            <li
              key={consignante.id}
              className="flex items-center gap-3 px-5 py-3"
            >
              <span
                className={[
                  'flex h-8 w-8 shrink-0 items-center justify-center rounded-full font-display text-sm',
                  indice === 0
                    ? 'bg-petal-300 text-seed-800'
                    : 'bg-petal-300/15 text-petal-200 ring-1 ring-petal-300/30 ring-inset',
                ].join(' ')}
              >
                {indice + 1}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-cream-50">
                  {consignante.nome}
                </p>
                <p className="text-xs text-cream-100/65">
                  {consignante.quantidade} peça
                  {consignante.quantidade === 1 ? '' : 's'} vendida
                  {consignante.quantidade === 1 ? '' : 's'}
                </p>
              </div>
              <span className="text-xs whitespace-nowrap tabular-nums text-petal-200">
                {formatarMoeda(consignante.valor_total)}
              </span>
            </li>
          ))}
        </ol>
      )}
    </Card>
  )
}

interface DestaquesProps {
  categoria: DashboardIndicadores['categoria_mais_vendida']
  marca: DashboardIndicadores['marca_mais_vendida']
}

export function Destaques({ categoria, marca }: DestaquesProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Card className="flex items-start gap-4">
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-cream-100 text-seed-600">
          <TagIcon className="h-5 w-5" />
        </span>
        <div>
          <p className="text-[0.62rem] tracking-[0.14em] text-seed-600 uppercase">
            Categoria destaque
          </p>
          <p className="mt-1 font-display text-xl text-seed-800">
            {categoria?.nome ?? 'Sem vendas'}
          </p>
          <p className="text-xs text-ink-600">
            {categoria
              ? `${categoria.quantidade} peça${categoria.quantidade === 1 ? '' : 's'} vendida${categoria.quantidade === 1 ? '' : 's'}`
              : 'Nenhuma venda no mês'}
          </p>
        </div>
      </Card>

      <Card className="flex items-start gap-4">
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-petal-200/60 text-seed-700">
          <SparkIcon className="h-5 w-5" />
        </span>
        <div>
          <p className="text-[0.62rem] tracking-[0.14em] text-seed-600 uppercase">
            Marca destaque
          </p>
          <p className="mt-1 font-display text-xl text-seed-800">
            {marca?.nome ?? 'Sem vendas'}
          </p>
          <p className="text-xs text-ink-600">
            {marca
              ? `${marca.quantidade} peça${marca.quantidade === 1 ? '' : 's'} vendida${marca.quantidade === 1 ? '' : 's'}`
              : 'Nenhuma venda no mês'}
          </p>
        </div>
      </Card>
    </div>
  )
}

export function ResumoMes({ indicadores }: RankingConsignantesProps) {
  return (
    <Card tone="dark">
      <div className="flex items-center gap-3">
        <TrophyIcon className="h-5 w-5 text-petal-300" />
        <p className="text-[0.62rem] tracking-[0.16em] text-petal-300 uppercase">
          Resumo do mês
        </p>
      </div>
      <div className="mt-4 space-y-2 text-sm">
        <div className="flex items-center justify-between gap-3">
          <span className="text-cream-100/70">Vendas concluídas</span>
          <span>{indicadores.total_vendas_mes}</span>
        </div>
        <div className="flex items-center justify-between gap-3">
          <span className="text-cream-100/70">Peças vendidas</span>
          <span>{indicadores.pecas_vendidas_mes}</span>
        </div>
        <div className="flex items-center justify-between gap-3">
          <span className="text-cream-100/70">Ticket médio</span>
          <span>{formatarMoeda(indicadores.ticket_medio_mes)}</span>
        </div>
        <div className="flex items-center justify-between gap-3 border-t border-white/10 pt-2">
          <span className="text-cream-100/70">Faturamento</span>
          <span className="font-display text-lg text-petal-200">
            {formatarMoeda(indicadores.faturamento_mes)}
          </span>
        </div>
      </div>
    </Card>
  )
}
