import { useState } from 'react'

import type { DescontoTipo } from '../../services/vendas'
import type { ItemCarrinho, TotaisCarrinho } from '../../utils/vendas'
import {
  calcularItemCarrinho,
  rotuloDescontoCarrinho,
  validarDesconto,
} from '../../utils/vendas'
import { formatarMoeda } from '../../utils/money'
import Card from '../Card'
import CurrencyInput from '../CurrencyInput'
import Input from '../Input'
import { CloseIcon, ReceiptIcon, TagIcon } from '../icons'
import PecaThumb from '../pecas/PecaThumb'

interface CarrinhoVendaProps {
  itens: ItemCarrinho[]
  nomesConsignantes: Map<number, string>
  totais: TotaisCarrinho
  onRemover: (pecaId: number) => void
  onAlterarDesconto: (
    pecaId: number,
    tipo: DescontoTipo | null,
    valor: string,
  ) => void
}

function BotaoTipo({
  ativo,
  children,
  onClick,
}: {
  ativo: boolean
  children: string
  onClick: () => void
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={[
        'rounded-full px-3 py-1 text-[11px] font-medium transition-colors',
        ativo ? 'bg-seed-800 text-cream-50' : 'text-seed-700 hover:bg-cream-100',
      ].join(' ')}
    >
      {children}
    </button>
  )
}

interface PromocaoEditorProps {
  item: ItemCarrinho
  onAplicar: (tipo: DescontoTipo, valor: string) => void
  onRemover: () => void
  onFechar: () => void
}

function PromocaoEditor({
  item,
  onAplicar,
  onRemover,
  onFechar,
}: PromocaoEditorProps) {
  const [tipo, setTipo] = useState<DescontoTipo>(item.descontoTipo ?? 'valor')
  const [valor, setValor] = useState(item.descontoValor)
  const erro = validarDesconto(item.peca, tipo, valor)
  const calculo = erro
    ? null
    : calcularItemCarrinho({
        ...item,
        descontoTipo: tipo,
        descontoValor: valor,
      })

  return (
    <div className="mt-3 rounded-xl border border-cream-200 bg-cream-50/60 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex rounded-full border border-cream-300 bg-white p-0.5">
          <BotaoTipo ativo={tipo === 'valor'} onClick={() => setTipo('valor')}>
            Valor (R$)
          </BotaoTipo>
          <BotaoTipo
            ativo={tipo === 'percentual'}
            onClick={() => setTipo('percentual')}
          >
            Porcentagem (%)
          </BotaoTipo>
        </div>
        <button
          type="button"
          onClick={onFechar}
          aria-label="Fechar promoção"
          className="rounded-full p-1 text-seed-600 transition-colors hover:bg-cream-100 hover:text-seed-800"
        >
          <CloseIcon className="h-3.5 w-3.5" />
        </button>
      </div>

      <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-[minmax(0,170px)_1fr]">
        {tipo === 'valor' ? (
          <CurrencyInput
            hideLabel
            label="Desconto em reais"
            value={valor}
            onValueChange={setValor}
            error={erro ?? undefined}
          />
        ) : (
          <Input
            hideLabel
            label="Desconto em porcentagem"
            inputMode="decimal"
            value={valor}
            placeholder="10"
            onChange={(event) => setValor(event.target.value)}
            error={erro ?? undefined}
            sufixo="%"
          />
        )}

        {calculo ? (
          <div className="text-xs text-ink-600">
            <p>
              De{' '}
              <span className="line-through">
                {formatarMoeda(calculo.valorOriginal)}
              </span>{' '}
              por{' '}
              <span className="font-semibold text-seed-800">
                {formatarMoeda(calculo.valorFinal)}
              </span>
            </p>
            <p className="mt-1">
              Loja {formatarMoeda(calculo.loja)} · Consignante{' '}
              {formatarMoeda(calculo.consignante)}
            </p>
          </div>
        ) : null}
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          disabled={Boolean(erro)}
          onClick={() => onAplicar(tipo, valor)}
          className="rounded-full bg-seed-800 px-3 py-1.5 text-xs font-medium text-cream-50 transition-colors hover:bg-seed-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Aplicar
        </button>
        <button
          type="button"
          onClick={onRemover}
          className="rounded-full border border-cream-300 bg-white px-3 py-1.5 text-xs font-medium text-seed-700 transition-colors hover:border-petal-400 hover:text-seed-800"
        >
          Remover
        </button>
      </div>
    </div>
  )
}

export default function CarrinhoVenda({
  itens,
  nomesConsignantes,
  totais,
  onRemover,
  onAlterarDesconto,
}: CarrinhoVendaProps) {
  const [promocaoAberta, setPromocaoAberta] = useState<number | null>(null)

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
          {itens.map((item) => {
            const { peca } = item
            const calculo = calcularItemCarrinho(item)
            const rotulo = rotuloDescontoCarrinho(item)
            const aberto = promocaoAberta === peca.id

            return (
              <li key={peca.id} className="px-5 py-3">
                <div className="flex items-center gap-3">
                  <PecaThumb
                    fotoPath={peca.foto_path}
                    alt={`Foto da peça ${peca.codigo}`}
                  />
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-mono text-seed-600">
                      {peca.codigo}
                    </p>
                    <p className="truncate text-sm text-ink-900">
                      {peca.descricao || 'Sem descrição'}
                    </p>
                    <p className="truncate text-xs text-ink-600">
                      {nomesConsignantes.get(peca.consignante_id) ??
                        'Consignante'}
                    </p>
                  </div>
                  <div className="shrink-0 text-right">
                    {calculo.descontoCentavos > 0 ? (
                      <p className="text-[0.65rem] text-ink-600 line-through">
                        {formatarMoeda(calculo.valorOriginal)}
                      </p>
                    ) : null}
                    <p className="text-sm font-medium text-seed-800">
                      {formatarMoeda(calculo.valorFinal)}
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
                </div>

                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      setPromocaoAberta(aberto ? null : peca.id)
                    }
                    aria-expanded={aberto}
                    className={[
                      'inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors',
                      aberto
                        ? 'border-petal-400 bg-petal-200 text-seed-800'
                        : 'border-cream-300 bg-cream-50 text-seed-700 hover:border-petal-400 hover:bg-cream-100',
                    ].join(' ')}
                  >
                    <TagIcon className="h-3 w-3" />
                    Promoção
                  </button>

                  {rotulo ? (
                    <>
                      <span
                        title={`Desconto aplicado: ${formatarMoeda(calculo.descontoCentavos)}`}
                        className="inline-flex items-center rounded-full border border-petal-300 bg-petal-200 px-2 py-0.5 text-[11px] font-semibold text-seed-800"
                      >
                        Promo {rotulo}
                      </span>
                      <span className="text-[10px] text-ink-600">
                        Loja {formatarMoeda(calculo.loja)} · Consignante{' '}
                        {formatarMoeda(calculo.consignante)}
                      </span>
                    </>
                  ) : null}
                </div>

                {aberto ? (
                  <PromocaoEditor
                    key={`${peca.id}-${item.descontoTipo ?? 'sem'}-${item.descontoValor}`}
                    item={item}
                    onAplicar={(tipo, valor) => {
                      onAlterarDesconto(peca.id, tipo, valor)
                      setPromocaoAberta(null)
                    }}
                    onRemover={() => {
                      onAlterarDesconto(peca.id, null, '')
                      setPromocaoAberta(null)
                    }}
                    onFechar={() => setPromocaoAberta(null)}
                  />
                ) : null}
              </li>
            )
          })}
        </ul>
      )}

      <div className="space-y-2 border-t border-cream-200 bg-cream-50/60 px-5 py-4 text-sm">
        <div className="flex items-center justify-between text-xs">
          <span className="text-ink-600">Subtotal</span>
          <span className="tabular-nums">{formatarMoeda(totais.subtotal)}</span>
        </div>
        {totais.descontos > 0 ? (
          <div className="flex items-center justify-between text-xs font-medium text-petal-700">
            <span>Descontos (promoções)</span>
            <span className="tabular-nums">
              -{formatarMoeda(totais.descontos)}
            </span>
          </div>
        ) : null}
        <div className="flex items-center justify-between">
          <span className="text-ink-600">Total a pagar</span>
          <span className="font-display text-lg text-seed-800">
            {formatarMoeda(totais.total)}
          </span>
        </div>
        <div className="flex items-center justify-between text-xs">
          <span className="text-ink-600">Comissão da loja</span>
          <span className="tabular-nums">
            {formatarMoeda(totais.comissaoLoja)}
          </span>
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
