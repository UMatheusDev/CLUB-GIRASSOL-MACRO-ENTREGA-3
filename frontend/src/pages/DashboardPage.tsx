import axios from 'axios'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Card from '../components/Card'
import PageHeader from '../components/PageHeader'
import FaturamentoChart from '../components/dashboard/FaturamentoChart'
import RankingConsignantes, {
  Destaques,
  ResumoMes,
} from '../components/dashboard/RankingConsignantes'
import {
  ReceiptIcon,
  SparkIcon,
  TagIcon,
  TrendIcon,
  UsersIcon,
} from '../components/icons'
import {
  obterDashboard,
  type DashboardIndicadores,
} from '../services/dashboard'
import { getApiErrorMessage } from '../services/apiError'
import { formatarMoeda } from '../utils/money'

function rotuloPeriodo(chave: string): string {
  const [ano, mes] = chave.split('-').map(Number)
  if (!ano || !mes) return chave
  return new Date(ano, mes - 1, 1).toLocaleDateString('pt-BR', {
    month: 'long',
    year: 'numeric',
  })
}

export default function DashboardPage() {
  const [indicadores, setIndicadores] = useState<DashboardIndicadores | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    obterDashboard(controller.signal)
      .then((dados) => {
        if (controller.signal.aborted) return
        setIndicadores(dados)
        setErro(null)
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || axios.isCancel(error)) return
        setErro(
          getApiErrorMessage(
            error,
            'Não foi possível carregar os indicadores do dashboard.',
          ),
        )
      })
      .finally(() => {
        if (!controller.signal.aborted) setCarregando(false)
      })

    return () => controller.abort()
  }, [versao])

  function recarregar() {
    setCarregando(true)
    setVersao((atual) => atual + 1)
  }

  const periodo = indicadores ? rotuloPeriodo(indicadores.periodo.mes) : null

  const kpis = indicadores
    ? [
        {
          rotulo: 'Peças em estoque',
          valor: String(indicadores.pecas_em_estoque),
          nota: 'Disponíveis para venda',
          icon: TagIcon,
        },
        {
          rotulo: 'Peças vendidas',
          valor: String(indicadores.pecas_vendidas_mes),
          nota: 'No mês atual',
          icon: ReceiptIcon,
        },
        {
          rotulo: 'Faturamento',
          valor: formatarMoeda(indicadores.faturamento_mes),
          nota: `${indicadores.total_vendas_mes} venda${indicadores.total_vendas_mes === 1 ? '' : 's'} no mês`,
          icon: SparkIcon,
        },
        {
          rotulo: 'Ticket médio',
          valor: formatarMoeda(indicadores.ticket_medio_mes),
          nota: 'Por venda concluída',
          icon: TrendIcon,
        },
      ]
    : []

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow={periodo ? `Mês atual · ${periodo}` : 'Mês atual'}
        title="Visão geral"
        description="Indicadores de desempenho do brechó, consolidados diretamente pelo banco de dados."
        actions={
          <Button
            variant="secondary"
            onClick={recarregar}
            disabled={carregando}
          >
            {carregando ? 'Atualizando...' : 'Atualizar'}
          </Button>
        }
      />

      {indicadores ? (
        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/consignantes"
            className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-seed-800 px-4 py-2 text-sm text-cream-100 shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:bg-seed-700 hover:shadow-md focus-visible:ring-2 focus-visible:ring-petal-400 focus-visible:ring-offset-2 focus-visible:outline-none"
          >
            <UsersIcon className="h-4 w-4 text-petal-400" />
            <strong className="font-semibold text-cream-50">
              {indicadores.total_consignantes}
            </strong>
            <span className="text-cream-100/75">
              {indicadores.total_consignantes === 1 ? 'cliente' : 'clientes'}
            </span>
          </Link>

          <Link
            to="/pecas"
            className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-seed-800 px-4 py-2 text-sm text-cream-100 shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:bg-seed-700 hover:shadow-md focus-visible:ring-2 focus-visible:ring-petal-400 focus-visible:ring-offset-2 focus-visible:outline-none"
          >
            <TagIcon className="h-4 w-4 text-petal-400" />
            <strong className="font-semibold text-cream-50">
              {indicadores.total_pecas}
            </strong>
            <span className="text-cream-100/75">
              {indicadores.total_pecas === 1
                ? 'peça no acervo'
                : 'peças no acervo'}
            </span>
          </Link>

          <Link
            to="/vendas"
            className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-seed-800 px-4 py-2 text-sm text-cream-100 shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:bg-seed-700 hover:shadow-md focus-visible:ring-2 focus-visible:ring-petal-400 focus-visible:ring-offset-2 focus-visible:outline-none"
          >
            <ReceiptIcon className="h-4 w-4 text-petal-400" />
            <strong className="font-semibold text-cream-50">
              {indicadores.total_vendas_mes}
            </strong>
            <span className="text-cream-100/75">
              {indicadores.total_vendas_mes === 1
                ? 'venda no mês'
                : 'vendas no mês'}
            </span>
          </Link>
        </div>
      ) : null}

      {erro ? (
        <Alert tone="error" title="Falha ao carregar" onClose={() => setErro(null)}>
          {erro}
        </Alert>
      ) : null}

      {carregando && !indicadores ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[0, 1, 2, 3].map((item) => (
              <Card key={item}>
                <div className="h-24 animate-pulse rounded-lg bg-cream-100" />
              </Card>
            ))}
          </div>
          <Card>
            <div className="h-64 animate-pulse rounded-lg bg-cream-100" />
          </Card>
        </>
      ) : indicadores ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {kpis.map((kpi) => (
              <Card key={kpi.rotulo} className="p-5">
                <div className="flex items-start justify-between gap-3">
                  <p className="text-xs font-medium tracking-[0.12em] text-seed-600 uppercase">
                    {kpi.rotulo}
                  </p>
                  <span className="flex h-9 w-9 items-center justify-center rounded-full bg-cream-100 text-seed-600">
                    <kpi.icon className="h-4 w-4" />
                  </span>
                </div>
                <p className="mt-4 font-display text-3xl break-words text-seed-800">
                  {kpi.valor}
                </p>
                <p className="mt-1 text-xs text-ink-600">{kpi.nota}</p>
              </Card>
            ))}
          </div>

          <div className="grid gap-4 lg:grid-cols-[1.6fr_1fr]">
            <FaturamentoChart dados={indicadores.faturamento_dias} />
            <RankingConsignantes indicadores={indicadores} />
          </div>

          <div className="grid gap-4 lg:grid-cols-[1fr_1.6fr]">
            <ResumoMes indicadores={indicadores} />
            <Destaques
              categoria={indicadores.categoria_mais_vendida}
              marca={indicadores.marca_mais_vendida}
            />
          </div>

          <p className="text-center text-[0.65rem] tracking-[0.14em] text-ink-600 uppercase">
            Consignantes ativas: {indicadores.consignantes_ativas} · dados do
            mês atual
          </p>
        </>
      ) : null}
    </div>
  )
}
