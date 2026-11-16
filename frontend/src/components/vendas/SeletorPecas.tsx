import type { Peca } from '../../services/pecas'
import { formatarMoeda } from '../../utils/money'
import Input from '../Input'
import { SearchIcon } from '../icons'

interface SeletorPecasProps {
  busca: string
  onBuscaChange: (valor: string) => void
  resultados: Peca[]
  carregando: boolean
  erro: string | null
  idsNoCarrinho: Set<number>
  onAdicionar: (peca: Peca) => void
}

export default function SeletorPecas({
  busca,
  onBuscaChange,
  resultados,
  carregando,
  erro,
  idsNoCarrinho,
  onAdicionar,
}: SeletorPecasProps) {
  const termo = busca.trim()

  return (
    <div>
      <div className="relative">
        <SearchIcon className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-ink-600/60" />
        <Input
          hideLabel
          label="Buscar peça disponível"
          placeholder="Buscar peça disponível por código, descrição ou marca..."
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
                return (
                  <li key={peca.id}>
                    <button
                      type="button"
                      disabled={noCarrinho}
                      onClick={() => onAdicionar(peca)}
                      className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-cream-50 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <span className="min-w-0">
                        <span className="block text-xs font-mono text-seed-600">
                          {peca.codigo}
                        </span>
                        <span className="block truncate text-sm text-ink-900">
                          {peca.descricao || 'Sem descrição'}
                        </span>
                        <span className="block text-xs text-ink-600">
                          {[peca.categoria, peca.tamanho].filter(Boolean).join(' · ') ||
                            '—'}
                        </span>
                      </span>
                      <span className="shrink-0 text-right">
                        <span className="block text-sm font-medium text-seed-800">
                          {formatarMoeda(peca.valor_venda)}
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
