import axios from 'axios'
import { useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Card from '../components/Card'
import DataTable, { type Column } from '../components/DataTable'
import EmptyState from '../components/EmptyState'
import Input from '../components/Input'
import PageHeader from '../components/PageHeader'
import { ReceiptIcon } from '../components/icons'
import type {
  ConsignacaoItem,
  FiltroConsignacao,
  RelatorioConsignacao,
} from '../services/consignanteRelatorios'
import { obterRelatorioConsignacao } from '../services/consignanteRelatorios'
import { getApiErrorMessage } from '../services/apiError'
import { formatarMoeda } from '../utils/money'
import { dataHoje, primeiroDiaMesAtual, periodoMesAnterior } from '../utils/periodo'
import { exportarConsignacaoPdf } from '../utils/consignantePdf'
import { rotuloDesconto } from '../utils/vendas'

interface ResumoCardProps {
  titulo: string
  valor: string
}

function ResumoCard({ titulo, valor }: ResumoCardProps) {
  return (
    <Card className="flex h-full min-w-0 flex-col justify-between gap-2 p-4">
      <p className="text-[0.62rem] font-medium tracking-[0.1em] whitespace-nowrap text-seed-600 uppercase">
        {titulo}
      </p>
      <p className="font-display text-lg leading-tight whitespace-nowrap text-seed-800 tabular-nums xl:text-xl">
        {valor}
      </p>
    </Card>
  )
}

export default function ConsignanteConsignacaoPage() {
  const { consignanteId } = useParams()
  const id = Number(consignanteId)
  const [inicio, setInicio] = useState(primeiroDiaMesAtual)
  const [fim, setFim] = useState(dataHoje)
  const [filtro, setFiltro] = useState<FiltroConsignacao>({
    data_inicio: primeiroDiaMesAtual(),
    data_fim: dataHoje(),
  })
  const [dados, setDados] = useState<RelatorioConsignacao | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [exportando, setExportando] = useState(false)
  const [erroPdf, setErroPdf] = useState<string | null>(null)

  useEffect(() => {
    if (!Number.isInteger(id) || id <= 0) return

    const controller = new AbortController()
    obterRelatorioConsignacao(id, filtro, controller.signal)
      .then((relatorio) => {
        if (controller.signal.aborted) return
        setDados(relatorio)
        setErro(null)
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || axios.isCancel(error)) return
        setErro(
          getApiErrorMessage(error, 'Não foi possível carregar a consignação.'),
        )
      })
      .finally(() => {
        if (!controller.signal.aborted) setCarregando(false)
      })

    return () => controller.abort()
  }, [id, filtro])

  function aplicarPeriodo(novoInicio: string, novoFim: string) {
    if (!novoInicio || !novoFim) {
      setErro('Informe as duas datas do período.')
      return
    }
    if (novoInicio > novoFim) {
      setErro('A data inicial não pode ser posterior à data final.')
      return
    }
    setErro(null)
    setCarregando(true)
    setFiltro({ data_inicio: novoInicio, data_fim: novoFim })
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    aplicarPeriodo(inicio, fim)
  }

  function usarMesAtual() {
    const novoInicio = primeiroDiaMesAtual()
    const novoFim = dataHoje()
    setInicio(novoInicio)
    setFim(novoFim)
    aplicarPeriodo(novoInicio, novoFim)
  }

  function usarMesAnterior() {
    const periodo = periodoMesAnterior()
    setInicio(periodo.inicio)
    setFim(periodo.fim)
    aplicarPeriodo(periodo.inicio, periodo.fim)
  }

  async function baixarPdf() {
    if (!dados) return
    setExportando(true)
    setErroPdf(null)
    try {
      await exportarConsignacaoPdf(dados)
    } catch {
      setErroPdf(
        'Não foi possível gerar o PDF. Verifique o bloqueio de downloads do navegador.',
      )
    } finally {
      setExportando(false)
    }
  }

  const colunas: Column<ConsignacaoItem>[] = [
    {
      key: 'data',
      header: 'Data',
      render: (item) => (
        <span className="whitespace-nowrap">{item.data_venda_formatada}</span>
      ),
    },
    {
      key: 'peca',
      header: 'Peça',
      render: (item) => (
        <div>
          <p className="font-mono text-xs text-seed-600">
            {item.codigo}{' '}
            <span className="font-sans text-ink-600">
              ({item.percentual_consignante}%)
            </span>
          </p>
          <p className="text-sm text-ink-900">
            {item.descricao || 'Sem descrição'}
          </p>
          {item.desconto_centavos > 0 ? (
            <span
              title={`Desconto aplicado: ${formatarMoeda(item.desconto_centavos)}`}
              className="mt-1 inline-flex rounded-full border border-petal-300 bg-petal-200 px-2 py-0.5 text-[0.65rem] font-semibold text-seed-800"
            >
              Promo {rotuloDesconto(item)}
            </span>
          ) : null}
        </div>
      ),
    },
    {
      key: 'valor',
      header: 'Valor',
      className: 'text-right',
      render: (item) => (
        <div className="text-right">
          <span className="block tabular-nums">
            {formatarMoeda(item.valor_centavos)}
          </span>
          {item.desconto_centavos > 0 ? (
            <span className="block text-[0.65rem] text-ink-600 line-through">
              {formatarMoeda(item.valor_original_centavos)}
            </span>
          ) : null}
        </div>
      ),
    },
    {
      key: 'loja',
      header: 'Loja',
      className: 'text-right',
      render: (item) => formatarMoeda(item.loja_centavos),
    },
    {
      key: 'repasse',
      header: 'Repasse',
      className: 'text-right',
      render: (item) => formatarMoeda(item.repasse_centavos),
    },
    {
      key: 'acumulado',
      header: 'Acumulado',
      className: 'text-right',
      render: (item) => (
        <span className="font-medium text-seed-800">
          {formatarMoeda(item.acumulado_repasse_centavos)}
        </span>
      ),
    },
  ]

  const resumo = dados?.resumo
  const idInvalido = !Number.isInteger(id) || id <= 0

  return (
    <div className="space-y-6">
      <Link
        to="/consignantes"
        className="inline-flex items-center gap-1 text-xs text-seed-600 hover:text-petal-700"
      >
        ← Voltar para Consignantes
      </Link>

      <PageHeader
        eyebrow="Prestação de contas"
        title="Consignação"
        description="Extrato financeiro das peças vendidas e do valor a repassar."
        actions={
          <Button onClick={baixarPdf} disabled={!dados || carregando || exportando}>
            {exportando ? 'Gerando PDF...' : 'Baixar PDF'}
          </Button>
        }
      />

      {erroPdf ? (
        <Alert tone="error" title="Falha no PDF" onClose={() => setErroPdf(null)}>
          {erroPdf}
        </Alert>
      ) : null}

      {dados ? (
        <Card className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-display text-xl text-seed-800">
              {dados.consignante.nome}
            </p>
            <p className="mt-1 text-xs text-ink-600">
              {[dados.consignante.cpf, dados.consignante.telefone, dados.consignante.email]
                .filter(Boolean)
                .join(' · ') || 'Sem dados de contato'}
            </p>
          </div>
          <span className="rounded-full bg-petal-200/60 px-3 py-1 text-xs text-seed-800">
            Repasse: {dados.consignante.resumo_comissao}
          </span>
        </Card>
      ) : null}

      <Card>
        <form
          onSubmit={handleSubmit}
          className="grid grid-cols-1 items-end gap-4 sm:grid-cols-2 xl:grid-cols-[1fr_1fr_auto_auto_auto]"
        >
          <Input
            label="Data inicial"
            type="date"
            value={inicio}
            max={fim || undefined}
            onChange={(event) => setInicio(event.target.value)}
          />
          <Input
            label="Data final"
            type="date"
            value={fim}
            min={inicio || undefined}
            onChange={(event) => setFim(event.target.value)}
          />
          <Button type="submit" disabled={carregando}>
            Aplicar
          </Button>
          <Button variant="secondary" onClick={usarMesAtual} disabled={carregando}>
            Mês atual
          </Button>
          <Button variant="secondary" onClick={usarMesAnterior} disabled={carregando}>
            Mês anterior
          </Button>
        </form>
      </Card>

      {idInvalido ? (
        <Alert tone="error" title="Consignante inválida">
          O identificador informado não é válido.
        </Alert>
      ) : erro ? (
        <Alert tone="error" title="Erro" onClose={() => setErro(null)}>
          {erro}
        </Alert>
      ) : null}

      {carregando && !dados ? (
        <Card>
          <div className="h-32 animate-pulse rounded-lg bg-cream-100" />
        </Card>
      ) : resumo ? (
        <>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 sm:gap-4 lg:grid-cols-4">
            <ResumoCard
              titulo="Peças cadastradas"
              valor={String(resumo.pecas_cadastradas)}
            />
            <ResumoCard
              titulo="Vendidas no período"
              valor={String(resumo.pecas_vendidas)}
            />
            <ResumoCard
              titulo="Disponíveis"
              valor={String(resumo.pecas_disponiveis)}
            />
            <ResumoCard
              titulo="Total vendido"
              valor={formatarMoeda(resumo.total_vendido_centavos)}
            />
            <ResumoCard
              titulo="Descontos"
              valor={formatarMoeda(resumo.total_descontos_centavos)}
            />
            <ResumoCard
              titulo="Loja"
              valor={formatarMoeda(resumo.total_loja_centavos)}
            />
            <ResumoCard
              titulo="A receber"
              valor={formatarMoeda(resumo.total_repasse_centavos)}
            />
          </div>

          <Card className="p-0">
            <div className="border-b border-cream-200 px-5 py-4">
              <h2 className="font-display text-lg text-seed-800">
                Vendas do período
              </h2>
              <p className="text-xs text-ink-600">
                Ordem cronológica, com acumulado do repasse.
              </p>
            </div>
            <div className="p-4 sm:p-5">
              {dados?.itens.length === 0 ? (
                <EmptyState
                  icon={<ReceiptIcon className="h-5 w-5" />}
                  title="Nenhuma venda no período"
                  description="Não há peças desta consignante vendidas no intervalo selecionado."
                />
              ) : (
                <DataTable
                  columns={colunas}
                  rows={dados?.itens ?? []}
                  keyExtractor={(item) => item.peca_id}
                  emptyMessage="Nenhuma venda no período."
                />
              )}
            </div>
          </Card>
        </>
      ) : null}
    </div>
  )
}
