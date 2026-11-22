import { api } from './api'

export interface ConsignanteRelatorioDados {
  id: number
  nome: string
  cpf: string
  telefone: string | null
  email: string | null
}

export interface ConsignacaoItem {
  data_venda: string
  data_venda_formatada: string
  peca_id: number
  codigo: string
  descricao: string | null
  percentual_loja: number
  percentual_consignante: number
  valor_original_centavos: number
  valor_centavos: number
  desconto_tipo: 'valor' | 'percentual' | null
  /** Basis points: 1500 = 15%. */
  desconto_percentual: number | null
  desconto_centavos: number
  loja_centavos: number
  repasse_centavos: number
  acumulado_repasse_centavos: number
}

export interface RelatorioConsignacao {
  consignante: ConsignanteRelatorioDados & { resumo_comissao: string }
  periodo: { data_inicio: string; data_fim: string }
  resumo: {
    pecas_cadastradas: number
    pecas_disponiveis: number
    pecas_vendidas: number
    total_vendido_centavos: number
    total_descontos_centavos: number
    total_loja_centavos: number
    total_repasse_centavos: number
  }
  itens: ConsignacaoItem[]
}

export interface PecaRelatorioItem {
  id: number
  codigo: string
  descricao: string | null
  categoria: string | null
  marca: string | null
  tamanho: string | null
  cor: string | null
  foto_path: string | null
  tipo_comissao: 'Fixa' | 'Variável'
  percentual_loja: number
  percentual_consignante: number
  valor_original_centavos: number
  valor_centavos: number
  valor_com_desconto_centavos: number
  desconto_tipo: 'valor' | 'percentual' | null
  /** Basis points: 1500 = 15%. */
  desconto_percentual: number | null
  desconto_centavos: number
  em_promocao: boolean
  loja_centavos: number
  repasse_centavos: number
  status: 'Disponivel' | 'Vendida' | 'Cancelada'
  data_cadastro: string
  data_cadastro_formatada: string
}

export interface GrupoPecas {
  total_pecas: number
  valor_total_centavos: number
  loja_total_centavos: number
  repasse_total_centavos: number
  itens: PecaRelatorioItem[]
}

export interface RelatorioPecas {
  consignante: ConsignanteRelatorioDados
  filtros: {
    data_inicio: string | null
    data_fim: string | null
    status: string
    tipo_comissao: string
  }
  resumo: {
    total_pecas: number
    valor_total_centavos: number
    loja_total_centavos: number
    repasse_total_centavos: number
  }
  grupos: {
    fixa?: GrupoPecas
    variavel?: GrupoPecas
  }
}

export interface FiltroConsignacao {
  data_inicio?: string
  data_fim?: string
}

export interface FiltroPecas {
  data_inicio?: string
  data_fim?: string
  status?: string
  tipo_comissao?: string
}

interface ApiEnvelope<T> {
  status: 'success' | 'error'
  data: T
}

export async function obterRelatorioConsignacao(
  consignanteId: number,
  filtro: FiltroConsignacao,
  signal?: AbortSignal,
): Promise<RelatorioConsignacao> {
  const response = await api.get<ApiEnvelope<RelatorioConsignacao>>(
    `/api/consignantes/${consignanteId}/relatorio-consignacao`,
    { params: filtro, signal },
  )
  return response.data.data
}

export async function obterRelatorioPecas(
  consignanteId: number,
  filtro: FiltroPecas,
  signal?: AbortSignal,
): Promise<RelatorioPecas> {
  const response = await api.get<ApiEnvelope<RelatorioPecas>>(
    `/api/consignantes/${consignanteId}/relatorio-pecas`,
    { params: filtro, signal },
  )
  return response.data.data
}
