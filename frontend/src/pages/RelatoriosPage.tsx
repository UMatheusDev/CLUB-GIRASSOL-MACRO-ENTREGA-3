import axios from 'axios'
import { useEffect, useState, type FormEvent } from 'react'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Card from '../components/Card'
import DataTable, { type Column } from '../components/DataTable'
import Input from '../components/Input'
import PageHeader from '../components/PageHeader'
import {
  obterRelatorio,
  type FiltroRelatorio,
  type Relatorio,
  type RelatorioConsignante,
} from '../services/relatorios'
import { getApiErrorMessage } from '../services/apiError'
import { formatarMoeda } from '../utils/money'
import { exportarRelatorioPdf } from '../utils/relatorioPdf'

const FORMAS = [
  { chave: 'Pix', rotulo: 'Pix' },
  { chave: 'Dinheiro', rotulo: 'Dinheiro' },
  { chave: 'Cartao de Credito', rotulo: 'Cartão de Crédito' },
  { chave: 'Credito Club', rotulo: 'Crédito do Club' },
  { chave: 'Nao Informado', rotulo: 'Não Informado (histórico)' },
]

function dataIsoLocal(data: Date): string {
  const ajustada = new Date(data.getTime() - data.getTimezoneOffset() * 60000)
  return ajustada.toISOString().slice(0, 10)
}

function primeiroDiaDoMes(): string {
  return `${dataIsoLocal(new Date()).slice(0, 7)}-01`
}

function hojeIso(): string {
  return dataIsoLocal(new Date())
}

export default function RelatoriosPage() {
  const [inicio, setInicio] = useState(primeiroDiaDoMes)
  const [fim, setFim] = useState(hojeIso)
  const [filtro, setFiltro] = useState<FiltroRelatorio>({
    data_inicio: primeiroDiaDoMes(),
    data_fim: hojeIso(),
  })
  const [dados, setDados] = useState<Relatorio | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [erroFiltro, setErroFiltro] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)
  const [exportando, setExportando] = useState(false)
  const [erroPdf, setErroPdf] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    obterRelatorio(filtro, controller.signal)
      .then((relatorio) => {
        if (controller.signal.aborted) return
        setDados(relatorio)
        setErro(null)
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || axios.isCancel(error)) return
        setErro(
          getApiErrorMessage(error, 'Não foi possível gerar o relatório.'),
        )
      })
      .finally(() => {
        if (!controller.signal.aborted) setCarregando(false)
      })

    return () => controller.abort()
  }, [filtro, versao])

  function aplicarPeriodo(novoInicio: string, novoFim: string) {
    if (!novoInicio || !novoFim) {
      setErroFiltro('Informe as duas datas do período.')
      return
    }
    if (novoInicio > novoFim) {
      setErroFiltro('A data inicial não pode ser posterior à data final.')
      return
    }
    setErroFiltro(null)
    setCarregando(true)
    setFiltro({ data_inicio: novoInicio, data_fim: novoFim })
    setVersao((atual) => atual + 1)
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    aplicarPeriodo(inicio, fim)
  }

  function usarMesAtual() {
    const novoInicio = primeiroDiaDoMes()
    const novoFim = hojeIso()
    setInicio(novoInicio)
    setFim(novoFim)
    aplicarPeriodo(novoInicio, novoFim)
  }

  async function exportar() {
    if (!dados) return
    setExportando(true)
    setErroPdf(null)
    try {
      await exportarRelatorioPdf(dados)
    } catch {
      setErroPdf(
        'Não foi possível gerar o PDF. Tente novamente ou verifique o bloqueio de downloads do navegador.',
      )
    } finally {
      setExportando(false)
    }
  }

  const colunas: Column<RelatorioConsignante>[] = [
    {
      key: 'id',
      header: 'ID',
      className: 'w-16 text-xs text-ink-600',
      render: (item) => `#${item.consignante_id}`,
    },
    {
      key: 'nome',
      header: 'Consignante',
      render: (item) => (
        <span className="font-medium text-seed-800">{item.nome}</span>
      ),
    },
    {
      key: 'pecas',
      header: 'Peças vendidas',
      className: 'text-right',
      headerClassName: 'text-right',
      render: (item) => item.quantidade_pecas,
    },
    {
      key: 'descontos',
      header: 'Descontos',
      className: 'text-right whitespace-nowrap',
      headerClassName: 'text-right whitespace-nowrap',
      render: (item) =>
        item.desconto_concedido > 0
          ? formatarMoeda(item.desconto_concedido)
          : '—',
    },
    {
      key: 'valor',
      header: 'Valor a receber',
      className: 'text-right',
      headerClassName: 'text-right',
      render: (item) => (
        <span className="tabular-nums">{formatarMoeda(item.valor_a_receber)}</span>
      ),
    },
  ]

  const totalPecas =
    dados?.por_consignante.reduce(
      (total, item) => total + item.quantidade_pecas,
      0,
    ) ?? 0
  const totalReceber =
    dados?.por_consignante.reduce(
      (total, item) => total + item.valor_a_receber,
      0,
    ) ?? 0
  const totalFormas = dados
    ? Object.values(dados.por_forma_pagamento).reduce(
        (total, valor) => total + valor,
        0,
      )
    : 0

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Prestação de contas"
        title="Relatórios"
        description="Consulte o desempenho financeiro por período e exporte o relatório para PDF."
        actions={
          <Button
            onClick={exportar}
            disabled={!dados || carregando || exportando}
          >
            {exportando ? 'Gerando PDF...' : 'Exportar para PDF'}
          </Button>
        }
      />

      {erroPdf ? (
        <Alert tone="error" title="Falha na exportação" onClose={() => setErroPdf(null)}>
          {erroPdf}
        </Alert>
      ) : null}

      <Card>
        <form
          onSubmit={handleSubmit}
          className="grid grid-cols-1 items-end gap-4 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_auto_auto]"
        >
          <Input
            label="Data inicial"
            type="date"
            value={inicio}
            onChange={(event) => setInicio(event.target.value)}
            max={fim || undefined}
          />
          <Input
            label="Data final"
            type="date"
            value={fim}
            onChange={(event) => setFim(event.target.value)}
            min={inicio || undefined}
          />
          <Button type="submit" disabled={carregando}>
            {carregando ? 'Consultando...' : 'Gerar relatório'}
          </Button>
          <Button
            variant="secondary"
            onClick={usarMesAtual}
            disabled={carregando}
          >
            Mês atual
          </Button>
        </form>
        {erroFiltro ? (
          <p className="mt-3 text-xs text-rose-600">{erroFiltro}</p>
        ) : null}
      </Card>

      {erro ? (
        <Alert tone="error" title="Erro ao consultar" onClose={() => setErro(null)}>
          {erro}
        </Alert>
      ) : null}

      {carregando && !dados ? (
        <Card>
          <div className="h-48 animate-pulse rounded-lg bg-cream-100" />
        </Card>
      ) : dados ? (
        <>
          <div>
            <p className="text-[0.65rem] tracking-[0.16em] text-seed-600 uppercase">
              Período consultado · {dados.periodo.data_inicio} a{' '}
              {dados.periodo.data_fim}
            </p>
            <div className="mt-3 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-6">
              <Card className="p-5">
                <p className="text-xs font-medium tracking-[0.12em] text-seed-600 uppercase">
                  Total de vendas
                </p>
                <p className="mt-3 font-display text-3xl text-seed-800">
                  {dados.resumo.total_vendas}
                </p>
                <p className="mt-1 text-xs text-ink-600">Transações concluídas</p>
              </Card>
              <Card className="p-5">
                <p className="text-xs font-medium tracking-[0.12em] text-seed-600 uppercase">
                  Total bruto
                </p>
                <p className="mt-3 font-display text-3xl break-words text-seed-800">
                  {formatarMoeda(dados.resumo.total_bruto)}
                </p>
                <p className="mt-1 text-xs text-ink-600">Faturamento do período</p>
              </Card>
              <Card className="p-5">
                <p className="text-xs font-medium tracking-[0.12em] text-seed-600 uppercase">
                  Descontos (promoções)
                </p>
                <p className="mt-3 font-display text-3xl break-words text-seed-800">
                  {formatarMoeda(dados.resumo.total_descontos)}
                </p>
                <p className="mt-1 text-xs text-ink-600">Concedidos no período</p>
              </Card>
              <Card className="p-5">
                <p className="text-xs font-medium tracking-[0.12em] text-seed-600 uppercase">
                  Comissão da loja
                </p>
                <p className="mt-3 font-display text-3xl break-words text-seed-800">
                  {formatarMoeda(dados.resumo.comissao_loja)}
                </p>
                <p className="mt-1 text-xs text-ink-600">Parte da loja</p>
              </Card>
              <Card className="p-5">
                <p className="text-xs font-medium tracking-[0.12em] text-seed-600 uppercase">
                  Repasse consignantes
                </p>
                <p className="mt-3 font-display text-3xl break-words text-seed-800">
                  {formatarMoeda(dados.resumo.valor_consignantes)}
                </p>
                <p className="mt-1 text-xs text-ink-600">A pagar às consignantes</p>
              </Card>
              <Card className="p-5">
                <p className="text-xs font-medium tracking-[0.12em] text-seed-600 uppercase">
                  Ticket médio
                </p>
                <p className="mt-3 font-display text-3xl break-words text-seed-800">
                  {formatarMoeda(dados.resumo.ticket_medio)}
                </p>
                <p className="mt-1 text-xs text-ink-600">Por venda</p>
              </Card>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-[1fr_1.5fr]">
            <Card>
              <h2 className="font-display text-lg text-seed-800">
                Formas de pagamento
              </h2>
              <p className="text-xs text-ink-600">
                Total arrecadado no período por forma.
              </p>

              <div className="mt-5 space-y-4">
                {FORMAS.map((forma) => {
                  const valor = dados.por_forma_pagamento[forma.chave] ?? 0
                  const percentual =
                    totalFormas > 0 ? (valor / totalFormas) * 100 : 0
                  return (
                    <div key={forma.chave}>
                      <div className="flex items-baseline justify-between gap-3 text-sm">
                        <span className="text-ink-700">{forma.rotulo}</span>
                        <span className="font-medium tabular-nums text-seed-800">
                          {formatarMoeda(valor)}
                        </span>
                      </div>
                      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-cream-100">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-petal-400 to-petal-600"
                          style={{ width: `${percentual}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-cream-200 pt-3 text-sm">
                <span className="text-ink-600">Total recebido</span>
                <span className="font-display text-lg text-seed-800">
                  {formatarMoeda(totalFormas)}
                </span>
              </div>
            </Card>

            <Card className="p-0">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-cream-200 px-5 py-4">
                <div>
                  <h2 className="font-display text-lg text-seed-800">
                    Resumo por consignante
                  </h2>
                  <p className="text-xs text-ink-600">
                    Ordenado pelo valor a receber no período.
                  </p>
                </div>
                <span className="rounded-full bg-cream-100 px-3 py-1 text-[0.65rem] text-seed-700">
                  {dados.por_consignante.length} consignante
                  {dados.por_consignante.length === 1 ? '' : 's'}
                </span>
              </div>

              <div className="p-4 sm:p-5">
                <DataTable
                  columns={colunas}
                  rows={dados.por_consignante}
                  keyExtractor={(item) => item.consignante_id}
                  emptyMessage="Nenhuma consignante com vendas neste período."
                />
                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-cream-200 pt-3 text-sm">
                  <span className="text-ink-600">
                    {totalPecas} peça{totalPecas === 1 ? '' : 's'} vendida
                    {totalPecas === 1 ? '' : 's'}
                  </span>
                  <span className="font-display text-lg text-seed-800">
                    Total a repassar: {formatarMoeda(totalReceber)}
                  </span>
                </div>
              </div>
            </Card>
          </div>
        </>
      ) : null}
    </div>
  )
}
