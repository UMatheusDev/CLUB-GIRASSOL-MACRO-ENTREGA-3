import type { FormaPagamento } from '../services/vendas'

export const FORMAS_PAGAMENTO: FormaPagamento[] = [
  'Pix',
  'Dinheiro',
  'Cartao de Credito',
  'Credito Club',
]

export const ROTULOS_FORMA: Record<FormaPagamento, string> = {
  Pix: 'Pix',
  Dinheiro: 'Dinheiro',
  'Cartao de Credito': 'Cartão de Crédito',
  'Credito Club': 'Crédito Club',
  'Nao Informado': 'Não Informado (histórico)',
}

export interface ValoresComissao {
  loja: number
  consignante: number
}

export interface PagamentoForm {
  uid: string
  forma: FormaPagamento
  valor: string
}

export function dividirValor(
  valor: number,
  percentualConsignante: number,
): ValoresComissao {
  const parteConsignante = Math.floor(
    (valor * percentualConsignante + 50) / 100,
  )
  return { loja: valor - parteConsignante, consignante: parteConsignante }
}

export interface TotaisCarrinho {
  total: number
  comissaoLoja: number
  valorConsignantes: number
}

export function calcularTotais(
  itens: Array<{ valor_venda: number; comissao_consignante: number }>,
): TotaisCarrinho {
  return itens.reduce<TotaisCarrinho>(
    (acumulado, item) => {
      const divisao = dividirValor(item.valor_venda, item.comissao_consignante)
      return {
        total: acumulado.total + item.valor_venda,
        comissaoLoja: acumulado.comissaoLoja + divisao.loja,
        valorConsignantes: acumulado.valorConsignantes + divisao.consignante,
      }
    },
    { total: 0, comissaoLoja: 0, valorConsignantes: 0 },
  )
}

export function rotuloForma(forma: FormaPagamento): string {
  return ROTULOS_FORMA[forma] ?? forma
}
