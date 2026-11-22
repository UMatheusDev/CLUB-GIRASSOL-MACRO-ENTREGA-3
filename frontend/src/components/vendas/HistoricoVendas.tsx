import { useState } from 'react'

import type { StatusVenda, Venda } from '../../services/vendas'
import { formatarMoeda } from '../../utils/money'
import { dividirValor, rotuloDesconto, rotuloForma } from '../../utils/vendas'
import Alert from '../Alert'
import Card from '../Card'
import { ClockIcon } from '../icons'

const ESTILOS_STATUS: Record<StatusVenda, string> = {
  Concluida: 'border-emerald-200 bg-emerald-50 text-emerald-800',
  Cancelada: 'border-rose-200 bg-rose-50 text-rose-800',
}

const ROTULOS_STATUS: Record<StatusVenda, string> = {
  Concluida: 'Concluída',
  Cancelada: 'Cancelada',
}

function formatarDataHora(iso: string | null): string {
  if (!iso) return '—'
  const data = new Date(iso)
  if (Number.isNaN(data.getTime())) return '—'
  return data.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

interface HistoricoVendasProps {
  vendas: Venda[]
  carregando: boolean
  erro: string | null
  onExcluir: (venda: Venda) => void
}

export default function HistoricoVendas({
  vendas,
  carregando,
  erro,
  onExcluir,
}: HistoricoVendasProps) {
  const [expandida, setExpandida] = useState<number | null>(null)

  if (carregando) {
    return (
      <p className="animate-pulse rounded-2xl border border-dashed border-cream-300 px-4 py-10 text-center text-sm text-ink-600">
        Carregando histórico de vendas...
      </p>
    )
  }

  if (erro) {
    return (
      <Alert tone="error" title="Erro ao carregar o histórico">
        {erro}
      </Alert>
    )
  }

  if (vendas.length === 0) {
    return (
      <div className="flex flex-col items-center rounded-2xl border border-dashed border-cream-300 px-6 py-14 text-center">
        <ClockIcon className="h-6 w-6 text-seed-500" />
        <h2 className="mt-3 font-display text-xl text-seed-800">
          Nenhuma venda registrada
        </h2>
        <p className="mt-2 max-w-md text-sm text-ink-600">
          As vendas concluídas no PDV aparecerão aqui com detalhes de peças,
          comissões e formas de pagamento.
        </p>
      </div>
    )
  }

  return (
    <Card className="p-0">
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-cream-200">
              {['Data', 'Grupo', 'Total', 'Pagamentos', 'Status', 'Ações'].map(
                (titulo, indice) => (
                  <th
                    key={`${titulo}-${indice}`}
                    scope="col"
                    className="px-4 py-3 text-xs font-medium tracking-[0.12em] text-seed-600 uppercase"
                  >
                    {titulo}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {vendas.map((venda) => {
              const aberta = expandida === venda.id
              const pagamentos = venda.pagamentos.map((pagamento) => ({
                forma: rotuloForma(pagamento.forma_pagamento),
                valor: formatarMoeda(pagamento.valor),
              }))

              return (
                <VendaLinha
                  key={venda.id}
                  venda={venda}
                  pagamentos={pagamentos}
                  aberta={aberta}
                  onToggle={() => setExpandida(aberta ? null : venda.id)}
                  onExcluir={() => onExcluir(venda)}
                />
              )
            })}
          </tbody>
        </table>
      </div>
    </Card>
  )
}

interface VendaLinhaProps {
  venda: Venda
  pagamentos: Array<{ forma: string; valor: string }>
  aberta: boolean
  onToggle: () => void
  onExcluir: () => void
}

function VendaLinha({
  venda,
  pagamentos,
  aberta,
  onToggle,
  onExcluir,
}: VendaLinhaProps) {
  return (
    <>
      <tr className="border-b border-cream-100 last:border-0 hover:bg-cream-50">
        <td className="px-4 py-3 whitespace-nowrap">
          {formatarDataHora(venda.created_at)}
        </td>
        <td className="px-4 py-3">
          <span className="font-mono text-xs" title={venda.identificador_grupo}>
            {venda.identificador_grupo.slice(0, 8)}…
          </span>
        </td>
        <td className="px-4 py-3 font-medium whitespace-nowrap text-seed-800 tabular-nums">
          {formatarMoeda(venda.valor_total)}
        </td>
        <td className="px-4 py-3 text-xs text-ink-600">
          {pagamentos.length > 0 ? (
            <div className="flex flex-col gap-1">
              {pagamentos.map((pagamento, indice) => (
                <span
                  key={`${pagamento.forma}-${indice}`}
                  className="whitespace-nowrap tabular-nums"
                >
                  {pagamento.forma} {pagamento.valor}
                </span>
              ))}
            </div>
          ) : (
            '—'
          )}
        </td>
        <td className="px-4 py-3">
          <span
            className={[
              'inline-flex rounded-full border px-2.5 py-0.5 text-[0.65rem] font-medium tracking-wide',
              ESTILOS_STATUS[venda.status_venda],
            ].join(' ')}
          >
            {ROTULOS_STATUS[venda.status_venda]}
          </span>
        </td>
        <td className="px-4 py-3 text-right">
          <div className="flex items-center justify-end gap-3">
            <button
              type="button"
              onClick={onExcluir}
              className="text-xs font-medium text-rose-700 hover:text-rose-800"
            >
              Excluir
            </button>
            <button
              type="button"
              onClick={onToggle}
              aria-expanded={aberta}
              className="text-xs font-medium text-seed-600 hover:text-petal-700"
            >
              {aberta ? 'Recolher' : 'Detalhes'}
            </button>
          </div>
        </td>
      </tr>

      {aberta ? (
        <tr className="border-b border-cream-100 bg-cream-50/60">
          <td colSpan={6} className="px-4 py-4">
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-[1.6fr_1fr]">
              <div className="overflow-hidden rounded-xl border border-cream-200 bg-white">
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-cream-200 text-[0.6rem] tracking-[0.1em] text-seed-600 uppercase">
                      <th className="px-3 py-2">Peça</th>
                      <th className="px-3 py-2">Consignante</th>
                      <th className="px-3 py-2 text-right">Vendido</th>
                      <th className="px-3 py-2 text-right">Loja</th>
                      <th className="px-3 py-2 text-right">Consignante</th>
                    </tr>
                  </thead>
                  <tbody>
                    {venda.itens.map((item) => {
                      const divisao = dividirValor(
                        item.valor_vendido,
                        item.comissao_consignante,
                      )
                      return (
                        <tr
                          key={item.id}
                          className="border-b border-cream-100 last:border-0"
                        >
                          <td className="px-3 py-2">
                            <span className="font-mono text-[0.65rem] text-seed-600">
                              {item.peca?.codigo ?? `#${item.peca_id}`}
                            </span>
                            <span className="block text-ink-900">
                              {item.peca?.descricao || 'Sem descrição'}
                            </span>
                          </td>
                          <td className="px-3 py-2">
                            {item.peca?.consignante ?? '—'}
                          </td>
                          <td className="px-3 py-2 text-right tabular-nums">
                            <span className="block">
                              {formatarMoeda(item.valor_vendido)}
                            </span>
                            {item.desconto_centavos > 0 ? (
                              <span className="block text-[0.6rem] text-ink-600">
                                <span className="line-through">
                                  {formatarMoeda(
                                    item.valor_original_centavos,
                                  )}
                                </span>{' '}
                                <span className="font-medium text-petal-700">
                                  {rotuloDesconto(item)}
                                </span>
                              </span>
                            ) : null}
                          </td>
                          <td className="px-3 py-2 text-right tabular-nums">
                            {formatarMoeda(divisao.loja)}
                          </td>
                          <td className="px-3 py-2 text-right tabular-nums">
                            {formatarMoeda(divisao.consignante)}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>

              <div className="space-y-2 rounded-xl border border-cream-200 bg-white p-4 text-xs">
                <p className="text-[0.62rem] tracking-[0.14em] text-seed-600 uppercase">
                  Resumo do grupo
                </p>
                {venda.desconto_total_centavos > 0 ? (
                  <div className="flex items-center justify-between text-petal-700">
                    <span>Descontos</span>
                    <span className="tabular-nums">
                      -{formatarMoeda(venda.desconto_total_centavos)}
                    </span>
                  </div>
                ) : null}
                <div className="flex items-center justify-between">
                  <span className="text-ink-600">Total</span>
                  <span className="tabular-nums text-seed-800">
                    {formatarMoeda(venda.valor_total)}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-ink-600">Comissão loja</span>
                  <span className="tabular-nums">
                    {formatarMoeda(venda.comissao_loja_total)}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-ink-600">Total consignantes</span>
                  <span className="tabular-nums">
                    {formatarMoeda(venda.valor_consignantes_total)}
                  </span>
                </div>
                <div className="border-t border-cream-200 pt-2">
                  <p className="text-ink-600">Pagamentos</p>
                  {pagamentos.length > 0 ? (
                    <div className="mt-1 flex flex-col gap-1">
                      {pagamentos.map((pagamento, indice) => (
                        <span
                          key={`${pagamento.forma}-${indice}`}
                          className="whitespace-nowrap tabular-nums leading-relaxed"
                        >
                          {pagamento.forma} {pagamento.valor}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-1">—</p>
                  )}
                </div>
                <p className="pt-1 font-mono text-[0.6rem] break-all text-ink-600">
                  {venda.identificador_grupo}
                </p>
              </div>
            </div>
          </td>
        </tr>
      ) : null}
    </>
  )
}
