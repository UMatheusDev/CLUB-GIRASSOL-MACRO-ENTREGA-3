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
import Select from '../components/Select'
import StatusBadge from '../components/StatusBadge'
import { TagIcon } from '../components/icons'
import PecaThumb from '../components/pecas/PecaThumb'
import type {
  FiltroPecas,
  GrupoPecas,
  PecaRelatorioItem,
  RelatorioPecas,
} from '../services/consignanteRelatorios'
import { obterRelatorioPecas } from '../services/consignanteRelatorios'
import { getApiErrorMessage } from '../services/apiError'
import { formatarMoeda } from '../utils/money'
import { exportarPecasConsignantePdf } from '../utils/consignantePdf'
import { rotuloDesconto } from '../utils/vendas'

function detalhes(item: PecaRelatorioItem): string {
  return (
    [item.categoria, item.marca, item.tamanho, item.cor]
      .filter(Boolean)
      .join(' · ') || '—'
  )
}

export default function ConsignantePecasPage() {
  const { consignanteId } = useParams()
  const id = Number(consignanteId)
  const [inicio, setInicio] = useState('')
  const [fim, setFim] = useState('')
  const [status, setStatus] = useState('todas')
  const [tipoComissao, setTipoComissao] = useState('todas')
  const [filtro, setFiltro] = useState<FiltroPecas>({})
  const [dados, setDados] = useState<RelatorioPecas | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [exportando, setExportando] = useState(false)
  const [erroPdf, setErroPdf] = useState<string | null>(null)

  useEffect(() => {
    if (!Number.isInteger(id) || id <= 0) return

    const controller = new AbortController()
    obterRelatorioPecas(id, filtro, controller.signal)
      .then((relatorio) => {
        if (controller.signal.aborted) return
        setDados(relatorio)
        setErro(null)
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || axios.isCancel(error)) return
        setErro(
          getApiErrorMessage(error, 'Não foi possível carregar as peças.'),
        )
      })
      .finally(() => {
        if (!controller.signal.aborted) setCarregando(false)
      })

    return () => controller.abort()
  }, [id, filtro])

  function aplicar(event: FormEvent) {
    event.preventDefault()
    if (inicio && fim && inicio > fim) {
      setErro('A data inicial não pode ser posterior à data final.')
      return
    }
    setErro(null)
    setCarregando(true)
    setFiltro({
      data_inicio: inicio || undefined,
      data_fim: fim || undefined,
      status,
      tipo_comissao: tipoComissao,
    })
  }

  function limpar() {
    setInicio('')
    setFim('')
    setStatus('todas')
    setTipoComissao('todas')
    setErro(null)
    setCarregando(true)
    setFiltro({ status: 'todas', tipo_comissao: 'todas' })
  }

  async function baixarPdf() {
    if (!dados) return
    setExportando(true)
    setErroPdf(null)
    try {
      await exportarPecasConsignantePdf(dados)
    } catch {
      setErroPdf(
        'Não foi possível gerar o PDF. Verifique o bloqueio de downloads do navegador.',
      )
    } finally {
      setExportando(false)
    }
  }

  const colunas: Column<PecaRelatorioItem>[] = [
    {
      key: 'foto',
      header: 'Foto',
      render: (item) => (
        <PecaThumb fotoPath={item.foto_path} alt={`Foto da peça ${item.codigo}`} />
      ),
    },
    {
      key: 'codigo',
      header: 'Código',
      render: (item) => (
        <span className="font-mono text-xs text-seed-700">{item.codigo}</span>
      ),
    },
    {
      key: 'descricao',
      header: 'Descrição',
      render: (item) => (
        <div>
          <span className="text-sm text-ink-900">
            {item.descricao || 'Sem descrição'}
          </span>
          {item.em_promocao ? (
            <span className="mt-0.5 block">
              <span className="inline-flex rounded-full border border-petal-300 bg-petal-200 px-2 py-0.5 text-[0.65rem] font-semibold text-seed-800">
                Promo {rotuloDesconto(item)}
              </span>
            </span>
          ) : null}
        </div>
      ),
    },
    {
      key: 'detalhes',
      header: 'Detalhes',
      render: (item) => (
        <span className="text-xs text-ink-600">{detalhes(item)}</span>
      ),
    },
    {
      key: 'comissao',
      header: 'Comissão',
      className: 'text-center whitespace-nowrap',
      render: (item) =>
        `${item.percentual_loja}/${item.percentual_consignante}`,
    },
    {
      key: 'valor',
      header: 'Valor',
      className: 'text-right whitespace-nowrap',
      render: (item) => {
        if (!item.em_promocao) {
          return formatarMoeda(item.valor_centavos)
        }
        return (
          <div className="text-right">
            <span className="block text-[0.65rem] text-ink-600 line-through">
              {formatarMoeda(item.valor_original_centavos)}
            </span>
            <span className="block font-medium text-seed-800">
              {formatarMoeda(item.valor_centavos)}
            </span>
          </div>
        )
      },
    },
    {
      key: 'loja',
      header: 'Loja',
      className: 'text-right whitespace-nowrap',
      render: (item) => formatarMoeda(item.loja_centavos),
    },
    {
      key: 'repasse',
      header: 'Repasse',
      className: 'text-right whitespace-nowrap',
      render: (item) => formatarMoeda(item.repasse_centavos),
    },
    {
      key: 'status',
      header: 'Status',
      render: (item) => <StatusBadge status={item.status} />,
    },
    {
      key: 'data',
      header: 'Data',
      render: (item) => (
        <span className="whitespace-nowrap text-xs">
          {item.data_cadastro_formatada}
        </span>
      ),
    },
  ]

  const secoes: Array<{ chave: string; titulo: string; grupo: GrupoPecas }> = []
  const idInvalido = !Number.isInteger(id) || id <= 0
  if (dados?.grupos.fixa && dados.grupos.fixa.total_pecas > 0) {
    secoes.push({
      chave: 'fixa',
      titulo: 'Comissão Fixa (65% / 35%)',
      grupo: dados.grupos.fixa,
    })
  }
  if (dados?.grupos.variavel && dados.grupos.variavel.total_pecas > 0) {
    secoes.push({
      chave: 'variavel',
      titulo: 'Comissão Variável',
      grupo: dados.grupos.variavel,
    })
  }

  return (
    <div className="space-y-6">
      <Link
        to="/consignantes"
        className="inline-flex items-center gap-1 text-xs text-seed-600 hover:text-petal-700"
      >
        ← Voltar para Consignantes
      </Link>

      <PageHeader
        eyebrow="Acervo da consignante"
        title="Peças cadastradas"
        description="Inventário, comissões e valor potencial ou realizado de cada peça."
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
          <span className="rounded-full bg-cream-100 px-3 py-1 text-xs text-seed-700">
            {dados.resumo.total_pecas} peça
            {dados.resumo.total_pecas === 1 ? '' : 's'}
          </span>
        </Card>
      ) : null}

      <Card>
        <form
          onSubmit={aplicar}
          className="grid grid-cols-1 items-end gap-4 sm:grid-cols-2 xl:grid-cols-[1fr_1fr_1fr_1fr_auto_auto]"
        >
          <Input
            label="Cadastro de"
            type="date"
            value={inicio}
            max={fim || undefined}
            onChange={(event) => setInicio(event.target.value)}
          />
          <Input
            label="Cadastro até"
            type="date"
            value={fim}
            min={inicio || undefined}
            onChange={(event) => setFim(event.target.value)}
          />
          <Select
            label="Status"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="todas">Todas</option>
            <option value="disponivel">Disponíveis</option>
            <option value="vendida">Vendidas</option>
          </Select>
          <Select
            label="Comissão"
            value={tipoComissao}
            onChange={(event) => setTipoComissao(event.target.value)}
          >
            <option value="todas">Todas</option>
            <option value="fixa">Fixa (65/35)</option>
            <option value="variavel">Variável</option>
          </Select>
          <Button type="submit" disabled={carregando}>
            Filtrar
          </Button>
          <Button variant="secondary" onClick={limpar} disabled={carregando}>
            Limpar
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
      ) : dados ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              ['Peças', String(dados.resumo.total_pecas)],
              ['Valor total', formatarMoeda(dados.resumo.valor_total_centavos)],
              ['Loja', formatarMoeda(dados.resumo.loja_total_centavos)],
              ['Repasse', formatarMoeda(dados.resumo.repasse_total_centavos)],
            ].map(([rotulo, valor]) => (
              <Card key={rotulo} className="p-4">
                <p className="text-[0.62rem] font-medium tracking-[0.1em] text-seed-600 uppercase">
                  {rotulo}
                </p>
                <p className="mt-2 font-display text-2xl break-words text-seed-800">
                  {valor}
                </p>
              </Card>
            ))}
          </div>

          {secoes.length === 0 ? (
            <EmptyState
              icon={<TagIcon className="h-5 w-5" />}
              title="Nenhuma peça encontrada"
              description="Ajuste os filtros ou cadastre peças para esta consignante."
            />
          ) : (
            secoes.map((secao) => (
              <Card key={secao.chave} className="p-0">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-cream-200 px-5 py-4">
                  <div>
                    <h2 className="font-display text-lg text-seed-800">
                      {secao.titulo}
                    </h2>
                    <p className="text-xs text-ink-600">
                      {secao.grupo.total_pecas} peça
                      {secao.grupo.total_pecas === 1 ? '' : 's'} ·{' '}
                      {formatarMoeda(secao.grupo.valor_total_centavos)} em valor
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-4 text-xs text-ink-600">
                    <span>
                      Loja:{' '}
                      <strong className="text-seed-700">
                        {formatarMoeda(secao.grupo.loja_total_centavos)}
                      </strong>
                    </span>
                    <span>
                      Repasse:{' '}
                      <strong className="text-seed-700">
                        {formatarMoeda(secao.grupo.repasse_total_centavos)}
                      </strong>
                    </span>
                  </div>
                </div>
                <div className="p-4 sm:p-5">
                  <DataTable
                    columns={colunas}
                    rows={secao.grupo.itens}
                    keyExtractor={(item) => item.id}
                    emptyMessage="Nenhuma peça neste grupo."
                  />
                </div>
              </Card>
            ))
          )}
        </>
      ) : null}
    </div>
  )
}
