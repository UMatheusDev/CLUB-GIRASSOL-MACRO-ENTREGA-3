import type { Peca } from '../../services/pecas'
import { formatarMoeda } from '../../utils/money'
import { rotuloDesconto } from '../../utils/vendas'
import Input from '../Input'
import { SearchIcon } from '../icons'

interface SeletorPecasProps {
  busca: string
  onBuscaChange: (valor: string) => void
  resultados: Peca[]
  carregando: boolean
  erro: string | null
  idsNoCarrinho: Set<number>
  nomesConsignantes: Map<number, string>
  onAdicionar: (peca: Peca) => void
}

export default function SeletorPecas({
  busca,
  onBuscaChange,
  resultados,
  carregando,
  erro,
  idsNoCarrinho,
  nomesConsignantes,
  onAdicionar,
}: SeletorPecasProps) {
  const termo = busca.trim()

  return (
    <div>
      <div className="relative">
        <SearchIcon className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-ink-600/60" />
        <Input
          hideLabel
          label="Buscar peça ou consignante"
          placeholder="Buscar por código, descrição, marca ou consignante..."
          value={busca}
          onChange={(event) => onBuscaChange(event.target.value)}
          className="pl-10"
          autoFocus
        />
      </div>

      {!termo ? (
        <p className="mt-2 text-xs text-ink-600">
          Apenas peças com status <span className="font-medium">Disponível</span>{' '}
          aparecem nos resultados (RN-06).
        </p>
      ) : null}

      {erro ? (
        <p className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
          {erro}
        </p>
      ) : null}

      {termo ? (
        <div className="mt-3 overflow-hidden rounded-xl border border-cream-200 bg-white">
          {carregando ? (
            <p className="animate-pulse px-4 py-6 text-center text-sm text-ink-600">
              Buscando peças disponíveis...
            </p>
          ) : resultados.length === 0 ? (
            <p className="px-4 py-6 text-center text-sm text-ink-600">
              Nenhuma peça disponível encontrada.
            </p>
          ) : (
            <ul className="max-h-72 divide-y divide-cream-100 overflow-y-auto">
              {resultados.map((peca) => {
                const noCarrinho = idsNoCarrinho.has(peca.id)
                const fixa =
                  peca.comissao_loja === 65 &&
                  peca.comissao_consignante === 35
                const rotuloComissao = fixa ? 'Fixa' : 'Variável'
                const seloComissao =
                  `${rotuloComissao} · ` +
                  `${peca.comissao_loja}/${peca.comissao_consignante}%`
                const detalheComissao =
                  `Comissão ${rotuloComissao} — Loja: ${peca.comissao_loja}% | ` +
                  `Consignante: ${peca.comissao_consignante}%`

                return (
                  <li key={peca.id}>
                    <button
                      type="button"
                      disabled={noCarrinho}
                      onClick={() => onAdicionar(peca)}
                      className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-cream-50 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <span className="min-w-0 flex-1">
                        <span className="flex flex-wrap items-center gap-1.5">
                          <span className="font-mono text-xs text-seed-600">
                            {peca.codigo}
                          </span>
                          <span
                            title={detalheComissao}
                            className={[
                              'inline-flex items-center whitespace-nowrap rounded-full border px-2 py-0.5 text-[11px]',
                              fixa
                                ? 'border-cream-300 bg-cream-100 font-medium text-seed-700'
                                : 'border-petal-300 bg-petal-200 font-semibold text-seed-800',
                            ].join(' ')}
                          >
                            {seloComissao}
                          </span>
                          {peca.em_promocao ? (
                            <span
                              title={`Promoção: ${rotuloDesconto(peca)}`}
                              className="inline-flex items-center whitespace-nowrap rounded-full border border-petal-300 bg-petal-200 px-2 py-0.5 text-[11px] font-semibold text-seed-800"
                            >
                              Promo {rotuloDesconto(peca)}
                            </span>
                          ) : null}
                        </span>
                        <span className="block truncate text-sm text-ink-900">
                          {peca.descricao || 'Sem descrição'}
                        </span>
                        <span className="block text-xs text-ink-600">
                          {[
                            peca.categoria,
                            peca.tamanho,
                            nomesConsignantes.get(peca.consignante_id),
                          ]
                            .filter(Boolean)
                            .join(' · ') || '—'}
                        </span>
                      </span>
                      <span className="shrink-0 text-right whitespace-nowrap">
                        {peca.em_promocao ? (
                          <span className="block text-[0.65rem] text-ink-600 line-through">
                            {formatarMoeda(peca.valor_venda)}
                          </span>
                        ) : null}
                        <span className="block text-sm font-medium text-seed-800">
                          {formatarMoeda(
                            peca.em_promocao
                              ? peca.valor_com_desconto_centavos
                              : peca.valor_venda,
                          )}
                        </span>
                        <span className="text-[0.65rem] text-ink-600">
                          {noCarrinho ? 'No carrinho' : 'Adicionar'}
                        </span>
                      </span>
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  )
}
