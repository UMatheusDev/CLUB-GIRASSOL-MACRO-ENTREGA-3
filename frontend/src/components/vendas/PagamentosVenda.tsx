import type { FormaPagamento } from '../../services/vendas'
import { formatarMoeda } from '../../utils/money'
import type { PagamentoForm } from '../../utils/vendas'
import { FORMAS_PAGAMENTO, ROTULOS_FORMA } from '../../utils/vendas'
import Button from '../Button'
import Card from '../Card'
import CurrencyInput from '../CurrencyInput'
import Input from '../Input'
import Select from '../Select'
import { CloseIcon } from '../icons'

interface PagamentosVendaProps {
  pagamentos: PagamentoForm[]
  total: number
  soma: number
  dataVenda: string
  dataMaxima: string
  enviando: boolean
  podeFinalizar: boolean
  onDataVendaChange: (data: string) => void
  onAdicionar: () => void
  onRemover: (uid: string) => void
  onAlterar: (
    uid: string,
    alteracoes: Partial<Pick<PagamentoForm, 'forma' | 'valor'>>,
  ) => void
  onFinalizar: () => void
}

export default function PagamentosVenda({
  pagamentos,
  total,
  soma,
  dataVenda,
  dataMaxima,
  enviando,
  podeFinalizar,
  onDataVendaChange,
  onAdicionar,
  onRemover,
  onAlterar,
  onFinalizar,
}: PagamentosVendaProps) {
  const diferenca = total - soma

  const mensagemDiferenca =
    total === 0
      ? 'Adicione peças ao carrinho para calcular o pagamento.'
      : diferenca > 0
        ? `Faltam ${formatarMoeda(diferenca)} para completar o total.`
        : diferenca < 0
          ? `Os pagamentos excedem o total em ${formatarMoeda(-diferenca)}.`
          : 'Pagamento completo — pronto para finalizar.'

  const corDiferenca =
    total === 0 || diferenca !== 0 ? 'text-ink-600' : 'text-emerald-700'

  return (
    <Card className="p-0">
      <div className="border-b border-cream-200 px-5 py-4">
        <h2 className="font-display text-lg text-seed-800">Pagamentos</h2>
        <p className="text-xs text-ink-600">
          Aceita divisão entre formas. A soma deve ser igual ao total (RN-07).
        </p>
      </div>

      <div className="border-b border-cream-200 px-5 py-4">
        <Input
          label="Data da venda"
          type="date"
          value={dataVenda}
          max={dataMaxima}
          onChange={(event) => onDataVendaChange(event.target.value)}
        />
        <p className="mt-1 text-[0.65rem] leading-relaxed text-ink-600">
          Use uma data anterior para lançar vendas retroativas.
        </p>
      </div>

      <div className="space-y-3 px-5 py-4">
        {pagamentos.map((pagamento, indice) => (
          <div
            key={pagamento.uid}
            className="grid grid-cols-1 items-center gap-2 sm:grid-cols-[1fr_150px_auto]"
          >
            <Select
              hideLabel
              label={`Forma de pagamento ${indice + 1}`}
              value={pagamento.forma}
              onChange={(event) =>
                onAlterar(pagamento.uid, {
                  forma: event.target.value as FormaPagamento,
                })
              }
            >
              {FORMAS_PAGAMENTO.map((forma) => {
                const desabilitada = forma === 'Credito Club'
                return (
                  <option
                    key={forma}
                    value={forma}
                    disabled={desabilitada}
                    title={
                      desabilitada
                        ? 'Disponível em breve com o sistema de crédito para clientes'
                        : undefined
                    }
                  >
                    {ROTULOS_FORMA[forma]}
                    {desabilitada ? ' (Em breve)' : ''}
                  </option>
                )
              })}
            </Select>

            <CurrencyInput
              hideLabel
              label={`Valor do pagamento ${indice + 1}`}
              value={pagamento.valor}
              onValueChange={(valor) => onAlterar(pagamento.uid, { valor })}
            />

            <button
              type="button"
              onClick={() => onRemover(pagamento.uid)}
              aria-label={`Remover pagamento ${indice + 1}`}
              disabled={pagamentos.length === 1}
              className="flex h-9 w-9 items-center justify-center rounded-full text-seed-600 transition-colors hover:bg-rose-50 hover:text-rose-700 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <CloseIcon className="h-4 w-4" />
            </button>
          </div>
        ))}

        <Button variant="secondary" onClick={onAdicionar} className="text-xs">
          + Adicionar forma de pagamento
        </Button>
      </div>

      <div className="space-y-2 border-t border-cream-200 bg-cream-50/60 px-5 py-4 text-sm">
        <div className="flex items-center justify-between">
          <span className="text-ink-600">Total a pagar</span>
          <span className="tabular-nums">{formatarMoeda(total)}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-ink-600">Recebido</span>
          <span className="tabular-nums">{formatarMoeda(soma)}</span>
        </div>
        <p className={`text-xs ${corDiferenca}`}>{mensagemDiferenca}</p>

        <Button
          fullWidth
          onClick={onFinalizar}
          disabled={!podeFinalizar}
          className="mt-2"
        >
          {enviando ? 'Finalizando...' : 'Finalizar venda'}
        </Button>
      </div>
    </Card>
  )
}
