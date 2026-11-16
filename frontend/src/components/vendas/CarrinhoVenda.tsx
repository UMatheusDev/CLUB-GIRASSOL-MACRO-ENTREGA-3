import type { Peca } from '../../services/pecas'
import type { TotaisCarrinho } from '../../utils/vendas'
import { formatarMoeda } from '../../utils/money'
import Card from '../Card'
import { CloseIcon, ReceiptIcon } from '../icons'
import PecaThumb from '../pecas/PecaThumb'

interface CarrinhoVendaProps {
  itens: Peca[]
  nomesConsignantes: Map<number, string>
  totais: TotaisCarrinho
  onRemover: (pecaId: number) => void
}

export default function CarrinhoVenda({
  itens,
  nomesConsignantes,
  totais,
  onRemover,
}: CarrinhoVendaProps) {
  return (
    <Card className="p-0">
      <div className="flex items-center justify-between border-b border-cream-200 px-5 py-4">
        <div>
          <h2 className="font-display text-lg text-seed-800">Carrinho</h2>
          <p className="text-xs text-ink-600">
            {itens.length} peça{itens.length === 1 ? '' : 's'} selecionada
            {itens.length === 1 ? '' : 's'}
          </p>
        </div>
        <ReceiptIcon className="h-5 w-5 text-seed-500" />
      </div>

      {itens.length === 0 ? (
        <p className="px-5 py-10 text-center text-sm leading-relaxed text-ink-600">
          Busque uma peça disponível acima para iniciar a venda.
        </p>
      ) : (
        <ul className="divide-y divide-cream-100">
          {itens.map((peca) => (
            <li key={peca.id} className="flex items-center gap-3 px-5 py-3">
              <PecaThumb
                fotoPath={peca.foto_path}
                alt={`Foto da peça ${peca.codigo}`}
              />
              <div className="min-w-0 flex-1">
                <p className="text-xs font-mono text-seed-600">{peca.codigo}</p>
                <p className="truncate text-sm text-ink-900">
                  {peca.descricao || 'Sem descrição'}
                </p>
                <p className="truncate text-xs text-ink-600">
                  {nomesConsignantes.get(peca.consignante_id) ?? 'Consignante'}
                </p>
              </div>
              <div className="text-right">
                <p className="text-sm font-medium text-seed-800">
                  {formatarMoeda(peca.valor_venda)}
                </p>
                <button
                  type="button"
                  onClick={() => onRemover(peca.id)}
                  className="mt-1 inline-flex items-center gap-1 text-[0.65rem] text-rose-700 hover:text-rose-800"
                >
                  <CloseIcon className="h-3 w-3" />
                  Remover
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      <div className="space-y-2 border-t border-cream-200 bg-cream-50/60 px-5 py-4 text-sm">
        <div className="flex items-center justify-between">
          <span className="text-ink-600">Total da venda</span>
          <span className="font-display text-lg text-seed-800">
            {formatarMoeda(totais.total)}
          </span>
        </div>
        <div className="flex items-center justify-between text-xs">
          <span className="text-ink-600">Comissão da loja</span>
          <span className="tabular-nums">{formatarMoeda(totais.comissaoLoja)}</span>
        </div>
        <div className="flex items-center justify-between text-xs">
          <span className="text-ink-600">Total consignantes</span>
          <span className="tabular-nums">
            {formatarMoeda(totais.valorConsignantes)}
          </span>
        </div>
      </div>
    </Card>
  )
}
