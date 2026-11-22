import { useState } from 'react'

import type { DescontoTipo } from '../../services/vendas'
import type { Peca } from '../../services/pecas'
import { aplicarPromocaoPeca } from '../../services/pecas'
import { getApiErrorMessage } from '../../services/apiError'
import { formatarMoeda, reaisParaCentavos } from '../../utils/money'
import {
  calcularItemCarrinho,
  descontoInicialDaPeca,
  validarDesconto,
} from '../../utils/vendas'
import Alert from '../Alert'
import Button from '../Button'
import CurrencyInput from '../CurrencyInput'
import Input from '../Input'
import Modal from '../Modal'

interface PromocaoPecaModalProps {
  peca: Peca
  onClose: () => void
  onSaved: (mensagem: string) => void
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

export default function PromocaoPecaModal({
  peca,
  onClose,
  onSaved,
}: PromocaoPecaModalProps) {
  const inicial = descontoInicialDaPeca(peca)
  const [tipo, setTipo] = useState<DescontoTipo>(inicial.tipo ?? 'valor')
  const [valor, setValor] = useState(inicial.valor)
  const [enviando, setEnviando] = useState(false)
  const [erroApi, setErroApi] = useState<string | null>(null)

  const erro = validarDesconto(peca, tipo, valor)
  const calculo = erro
    ? null
    : calcularItemCarrinho({
        peca,
        descontoTipo: tipo,
        descontoValor: valor,
      })

  async function aplicar() {
    if (erro || !calculo) return
    setEnviando(true)
    setErroApi(null)

    const descontoValor =
      tipo === 'valor'
        ? reaisParaCentavos(valor)
        : Number(valor.replace(',', '.'))

    try {
      await aplicarPromocaoPeca(peca.id, {
        desconto_tipo: tipo,
        desconto_valor: descontoValor,
      })
      onSaved(`Promoção aplicada em ${peca.codigo}.`)
    } catch (error) {
      setErroApi(
        getApiErrorMessage(error, 'Não foi possível aplicar a promoção.'),
      )
    } finally {
      setEnviando(false)
    }
  }

  async function remover() {
    setEnviando(true)
    setErroApi(null)

    try {
      await aplicarPromocaoPeca(peca.id, {
        desconto_tipo: null,
        desconto_valor: null,
      })
      onSaved(`Promoção removida de ${peca.codigo}.`)
    } catch (error) {
      setErroApi(
        getApiErrorMessage(error, 'Não foi possível remover a promoção.'),
      )
    } finally {
      setEnviando(false)
    }
  }

  return (
    <Modal
      open
      title="Promoção da peça"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={enviando}>
            Cancelar
          </Button>
          {peca.em_promocao ? (
            <Button
              variant="ghost"
              onClick={remover}
              disabled={enviando}
              className="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
            >
              Remover promoção
            </Button>
          ) : null}
          <Button
            onClick={aplicar}
            disabled={enviando || Boolean(erro)}
          >
            {enviando ? 'Salvando...' : 'Aplicar promoção'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <div className="rounded-xl border border-cream-200 bg-cream-50/60 p-3">
          <p className="font-mono text-xs text-seed-600">{peca.codigo}</p>
          <p className="text-sm text-ink-900">
            {peca.descricao || 'Sem descrição'}
          </p>
          <p className="mt-1 text-xs text-ink-600">
            Valor: {formatarMoeda(peca.valor_venda)} · Comissão:{' '}
            {peca.comissao_loja}/{peca.comissao_consignante}
          </p>
        </div>

        <div>
          <p className="mb-2 text-xs font-medium tracking-wide text-seed-700 uppercase">
            Tipo de desconto
          </p>
          <div className="inline-flex rounded-full border border-cream-300 bg-white p-0.5">
            <BotaoTipo
              ativo={tipo === 'valor'}
              onClick={() => setTipo('valor')}
            >
              Valor (R$)
            </BotaoTipo>
            <BotaoTipo
              ativo={tipo === 'percentual'}
              onClick={() => setTipo('percentual')}
            >
              Porcentagem (%)
            </BotaoTipo>
          </div>
        </div>

        {tipo === 'valor' ? (
          <CurrencyInput
            label="Desconto em reais"
            value={valor}
            onValueChange={setValor}
            error={erro ?? undefined}
          />
        ) : (
          <Input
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
          <div className="rounded-xl border border-petal-200 bg-petal-200/30 p-3 text-xs text-ink-700">
            <p>
              De{' '}
              <span className="line-through">
                {formatarMoeda(calculo.valorOriginal)}
              </span>{' '}
              por{' '}
              <span className="font-display text-lg text-seed-800">
                {formatarMoeda(calculo.valorFinal)}
              </span>
            </p>
            <p className="mt-1">
              Desconto: {formatarMoeda(calculo.descontoCentavos)} · Loja{' '}
              {formatarMoeda(calculo.loja)} · Consignante{' '}
              {formatarMoeda(calculo.consignante)}
            </p>
          </div>
        ) : null}

        {erroApi ? (
          <Alert tone="error" title="Erro na promoção">
            {erroApi}
          </Alert>
        ) : null}
      </div>
    </Modal>
  )
}
