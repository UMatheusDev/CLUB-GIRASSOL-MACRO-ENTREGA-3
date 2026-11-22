import type { Peca } from '../services/pecas'
import type { DescontoTipo, FormaPagamento } from '../services/vendas'
import { centavosParaReais, formatarMoeda, reaisParaCentavos } from './money'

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
  'Credito Club': 'Crédito do Club',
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

export interface ItemCarrinho {
  peca: Peca
  descontoTipo: DescontoTipo | null
  descontoValor: string
}

export interface TotaisCarrinho {
  subtotal: number
  descontos: number
  total: number
  comissaoLoja: number
  valorConsignantes: number
}

export interface CalculoItemCarrinho {
  valorOriginal: number
  descontoCentavos: number
  valorFinal: number
  loja: number
  consignante: number
}

export function calcularDescontoCentavos(
  peca: Peca,
  tipo: DescontoTipo | null,
  valor: string,
): number {
  if (!tipo) return 0

  if (tipo === 'valor') {
    const centavos = reaisParaCentavos(valor)
    if (centavos <= 0) return 0
    return Math.min(centavos, peca.valor_venda)
  }

  const percentual = Number(valor.replace(',', '.'))
  if (!Number.isFinite(percentual) || percentual <= 0 || percentual > 100) {
    return 0
  }

  const basisPoints = Math.round(percentual * 100)
  return Math.min(
    peca.valor_venda,
    Math.floor((peca.valor_venda * basisPoints + 5000) / 10000),
  )
}

export function validarDesconto(
  peca: Peca,
  tipo: DescontoTipo | null,
  valor: string,
): string | null {
  if (!tipo) return null

  if (tipo === 'valor') {
    const centavos = reaisParaCentavos(valor)
    if (centavos <= 0) return 'Informe um valor maior que zero.'
    if (centavos > peca.valor_venda) {
      return 'O desconto não pode ser maior que o valor da peça.'
    }
    return null
  }

  const percentual = Number(valor.replace(',', '.'))
  if (!Number.isFinite(percentual) || percentual <= 0) {
    return 'Informe um percentual maior que zero.'
  }
  if (percentual > 100) {
    return 'O percentual não pode ser maior que 100%.'
  }
  return null
}

export function calcularItemCarrinho(item: ItemCarrinho): CalculoItemCarrinho {
  const valorOriginal = item.peca.valor_venda
  const descontoCentavos = calcularDescontoCentavos(
    item.peca,
    item.descontoTipo,
    item.descontoValor,
  )
  const valorFinal = valorOriginal - descontoCentavos
  const divisao = dividirValor(valorFinal, item.peca.comissao_consignante)

  return {
    valorOriginal,
    descontoCentavos,
    valorFinal,
    ...divisao,
  }
}

export function calcularTotais(itens: ItemCarrinho[]): TotaisCarrinho {
  return itens.reduce<TotaisCarrinho>(
    (acumulado, item) => {
      const calculo = calcularItemCarrinho(item)
      return {
        subtotal: acumulado.subtotal + calculo.valorOriginal,
        descontos: acumulado.descontos + calculo.descontoCentavos,
        total: acumulado.total + calculo.valorFinal,
        comissaoLoja: acumulado.comissaoLoja + calculo.loja,
        valorConsignantes:
          acumulado.valorConsignantes + calculo.consignante,
      }
    },
    {
      subtotal: 0,
      descontos: 0,
      total: 0,
      comissaoLoja: 0,
      valorConsignantes: 0,
    },
  )
}

export function formatarPercentualBasisPoints(basisPoints: number): string {
  const percentual = basisPoints / 100
  return `${percentual.toLocaleString('pt-BR', {
    maximumFractionDigits: 2,
  })}%`
}

export function basisPointsParaTexto(basisPoints: number): string {
  return (basisPoints / 100).toLocaleString('pt-BR', {
    maximumFractionDigits: 2,
  })
}

export function descontoInicialDaPeca(peca: Peca): {
  tipo: DescontoTipo | null
  valor: string
} {
  if (!peca.em_promocao || !peca.desconto_tipo) {
    return { tipo: null, valor: '' }
  }
  if (peca.desconto_tipo === 'valor') {
    return {
      tipo: 'valor',
      valor: centavosParaReais(peca.desconto_centavos),
    }
  }
  return {
    tipo: 'percentual',
    valor: basisPointsParaTexto(peca.desconto_percentual ?? 0),
  }
}

export function rotuloDesconto(item: {
  desconto_tipo: DescontoTipo | null
  desconto_percentual: number | null
  desconto_centavos: number
}): string {
  if (!item.desconto_tipo || item.desconto_centavos <= 0) return ''

  if (item.desconto_tipo === 'percentual' && item.desconto_percentual) {
    return `-${formatarPercentualBasisPoints(item.desconto_percentual)}`
  }
  return `-${formatarMoeda(item.desconto_centavos)}`
}

export function rotuloDescontoCarrinho(item: ItemCarrinho): string {
  const calculo = calcularItemCarrinho(item)
  if (!item.descontoTipo || calculo.descontoCentavos <= 0) return ''

  if (item.descontoTipo === 'percentual') {
    const percentual = Number(item.descontoValor.replace(',', '.'))
    return `-${percentual.toLocaleString('pt-BR', {
      maximumFractionDigits: 2,
    })}%`
  }
  return `-${formatarMoeda(calculo.descontoCentavos)}`
}

export function rotuloForma(forma: FormaPagamento): string {
  return ROTULOS_FORMA[forma] ?? forma
}
