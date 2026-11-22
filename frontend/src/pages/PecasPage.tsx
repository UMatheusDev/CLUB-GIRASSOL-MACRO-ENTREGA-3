import axios from 'axios'
import { useEffect, useMemo, useState } from 'react'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Card from '../components/Card'
import DataTable, { type Column } from '../components/DataTable'
import Input from '../components/Input'
import PageHeader from '../components/PageHeader'
import Select from '../components/Select'
import StatusBadge from '../components/StatusBadge'
import { ClockIcon, SearchIcon } from '../components/icons'
import DeletePecaModal from '../components/pecas/DeletePecaModal'
import PecaFormModal from '../components/pecas/PecaFormModal'
import PecaThumb from '../components/pecas/PecaThumb'
import { listarConsignantes, type Consignante } from '../services/consignantes'
import {
  listarPecas,
  type Peca,
  type StatusPeca,
  type TipoComissaoFiltro,
} from '../services/pecas'
import { getApiErrorMessage } from '../services/apiError'
import { formatarData, formatarMoeda } from '../utils/money'
import { diasEmEstoque, pecaEstaParada } from '../utils/pecas'

type FiltroStatus = '' | StatusPeca

export default function PecasPage() {
  const [pecas, setPecas] = useState<Peca[]>([])
  const [consignantes, setConsignantes] = useState<Consignante[]>([])
  const [erroConsignantes, setErroConsignantes] = useState(false)
  const [busca, setBusca] = useState('')
  const [statusFiltro, setStatusFiltro] = useState<FiltroStatus>('')
  const [tipoComissaoFiltro, setTipoComissaoFiltro] =
    useState<TipoComissaoFiltro>('todas')
  const [versao, setVersao] = useState(0)
  const [carregando, setCarregando] = useState(true)
  const [erroCarga, setErroCarga] = useState<string | null>(null)
  const [formAberto, setFormAberto] = useState(false)
  const [emEdicao, setEmEdicao] = useState<Peca | null>(null)
  const [paraExcluir, setParaExcluir] = useState<Peca | null>(null)
  const [feedback, setFeedback] = useState<string | null>(null)

  const nomesConsignantes = useMemo(() => {
    const mapa = new Map<number, string>()
    consignantes.forEach((consignante) => {
      mapa.set(consignante.id, consignante.nome)
    })
    return mapa
  }, [consignantes])

  useEffect(() => {
    let ativo = true
    listarConsignantes()
      .then((dados) => {
        if (!ativo) return
        setConsignantes(dados)
        setErroConsignantes(false)
      })
      .catch(() => {
        if (ativo) setErroConsignantes(true)
      })
    return () => {
      ativo = false
    }
  }, [])

  useEffect(() => {
    if (!feedback) return
    const timer = setTimeout(() => setFeedback(null), 6000)
    return () => clearTimeout(timer)
  }, [feedback])

  useEffect(() => {
    const controller = new AbortController()

    const timer = setTimeout(() => {
      setCarregando(true)
      setErroCarga(null)

      listarPecas(
        {
          search: busca.trim() || undefined,
          status: statusFiltro || undefined,
          tipoComissao:
            tipoComissaoFiltro === 'todas'
              ? undefined
              : tipoComissaoFiltro,
        },
        controller.signal,
      )
        .then((dados) => {
          if (!controller.signal.aborted) setPecas(dados)
        })
        .catch((error: unknown) => {
          if (controller.signal.aborted || axios.isCancel(error)) return
          setErroCarga(
            getApiErrorMessage(error, 'Não foi possível carregar as peças.'),
          )
        })
        .finally(() => {
          if (!controller.signal.aborted) setCarregando(false)
        })
    }, 350)

    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [busca, statusFiltro, tipoComissaoFiltro, versao])

  function recarregar() {
    setVersao((atual) => atual + 1)
  }

  function abrirCadastro() {
    setEmEdicao(null)
    setFormAberto(true)
  }

  function abrirEdicao(peca: Peca) {
    setEmEdicao(peca)
    setFormAberto(true)
  }

  function tratarSalvo(mensagem: string) {
    setFormAberto(false)
    setEmEdicao(null)
    setFeedback(mensagem)
    recarregar()
  }

  function tratarExcluida(mensagem: string) {
    setParaExcluir(null)
    setFeedback(mensagem)
    recarregar()
  }

  const colunas: Column<Peca>[] = [
    {
      key: 'foto',
      header: 'Foto',
      render: (peca) => (
        <PecaThumb
          fotoPath={peca.foto_path}
          alt={`Foto da peça ${peca.codigo}`}
        />
      ),
    },
    {
      key: 'codigo',
      header: 'Código',
      className: 'whitespace-nowrap',
      headerClassName: 'whitespace-nowrap',
      render: (peca) => (
        <span className="font-mono text-xs text-seed-700">{peca.codigo}</span>
      ),
    },
    {
      key: 'descricao',
      header: 'Descrição',
      render: (peca) => (
        <div>
          <p className="font-medium text-seed-800">{peca.descricao || '—'}</p>
          <p className="text-xs text-ink-600">
            {[peca.categoria, peca.marca].filter(Boolean).join(' · ') || '—'}
          </p>
        </div>
      ),
    },
    {
      key: 'consignante',
      header: 'Consignante',
      render: (peca) => nomesConsignantes.get(peca.consignante_id) ?? '—',
    },
    {
      key: 'valor',
      header: 'Valor',
      className: 'whitespace-nowrap',
      headerClassName: 'whitespace-nowrap',
      render: (peca) => (
        <span className="whitespace-nowrap tabular-nums">
          {formatarMoeda(peca.valor_venda)}
        </span>
      ),
    },
    {
      key: 'comissao',
      header: 'Comissão',
      className: 'whitespace-nowrap text-center',
      headerClassName: 'whitespace-nowrap text-center',
      render: (peca) => {
        const fixa =
          peca.comissao_loja === 65 && peca.comissao_consignante === 35
        const rotulo = fixa ? 'Fixa' : 'Variável'
        const percentuais = `${peca.comissao_loja}% / ${peca.comissao_consignante}%`
        const detalhe =
          `Comissão ${rotulo} — Loja: ${peca.comissao_loja}% | ` +
          `Consignante: ${peca.comissao_consignante}%`

        return (
          <div
            className="flex flex-col items-center gap-1 whitespace-nowrap"
            title={detalhe}
          >
            <span
              className={[
                'inline-flex items-center rounded-full border px-2 py-0.5 text-[0.65rem] font-semibold tracking-wide',
                fixa
                  ? 'border-cream-300 bg-cream-100 text-seed-700'
                  : 'border-petal-300 bg-petal-200 text-seed-800',
              ].join(' ')}
            >
              {rotulo}
            </span>
            <span className="font-mono text-xs tabular-nums text-ink-600">
              {percentuais}
            </span>
          </div>
        )
      },
    },
    {
      key: 'status',
      header: 'Status',
      className: 'whitespace-nowrap',
      headerClassName: 'whitespace-nowrap',
      render: (peca) => {
        const parada = pecaEstaParada(peca)
        const dias = diasEmEstoque(peca)
        return (
          <div className="flex flex-col items-start gap-1 whitespace-nowrap">
            <StatusBadge status={peca.status} />
            {parada ? (
              <span
                title={`Disponível há ${dias} dias (mais de 60 — RN-13)`}
                className="inline-flex items-center gap-1 rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[0.6rem] font-medium tracking-wide text-amber-800"
              >
                <ClockIcon className="h-3 w-3" />
                Parada {dias}d
              </span>
            ) : null}
          </div>
        )
      },
    },
    {
      key: 'entrada',
      header: 'Entrada',
      className: 'whitespace-nowrap',
      headerClassName: 'whitespace-nowrap',
      render: (peca) => (
        <span className="whitespace-nowrap">{formatarData(peca.created_at)}</span>
      ),
    },
    {
      key: 'acoes',
      header: 'Ações',
      className: 'text-right',
      headerClassName: 'text-right',
      render: (peca) => (
        <div className="flex justify-end gap-1 whitespace-nowrap">
          <Button
            variant="ghost"
            className="px-2 py-1 text-xs"
            onClick={() => abrirEdicao(peca)}
          >
            Editar
          </Button>
          <Button
            variant="ghost"
            className="px-2 py-1 text-xs text-rose-700 hover:bg-rose-50 hover:text-rose-800"
            onClick={() => setParaExcluir(peca)}
          >
            Excluir
          </Button>
        </div>
      ),
    },
  ]

  const mensagemVazia =
    busca || statusFiltro || tipoComissaoFiltro !== 'todas'
      ? 'Nenhuma peça encontrada com esses filtros.'
      : 'Nenhuma peça cadastrada ainda.'

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Acervo"
        title="Peças"
        description="Roupas e acessórios em consignação, com foto, valor e comissões."
        actions={<Button onClick={abrirCadastro}>Nova peça</Button>}
      />

      {feedback ? (
        <Alert tone="success" onClose={() => setFeedback(null)}>
          {feedback}
        </Alert>
      ) : null}

      {erroConsignantes ? (
        <Alert tone="info">
          Não foi possível carregar as consignantes para os filtros e o
          formulário. Atualize a página para tentar novamente.
        </Alert>
      ) : null}

      <Card className="p-0">
        <div className="flex flex-col gap-3 border-b border-cream-200 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
          <div className="relative w-full max-w-md">
            <SearchIcon className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-ink-600/60" />
            <Input
              hideLabel
              label="Buscar peça"
              placeholder="Buscar por código, descrição, marca..."
              value={busca}
              onChange={(event) => setBusca(event.target.value)}
              className="pl-10"
            />
          </div>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <Select
              hideLabel
              name="status"
              label="Filtrar por status"
              value={statusFiltro}
              onChange={(event) =>
                setStatusFiltro(event.target.value as FiltroStatus)
              }
              className="sm:w-44"
            >
              <option value="">Todos os status</option>
              <option value="Disponivel">Disponíveis</option>
              <option value="Vendida">Vendidas</option>
              <option value="Cancelada">Canceladas</option>
            </Select>
            <Select
              hideLabel
              name="tipo_comissao"
              label="Filtrar por tipo de comissão"
              value={tipoComissaoFiltro}
              onChange={(event) =>
                setTipoComissaoFiltro(
                  event.target.value as TipoComissaoFiltro,
                )
              }
              className="sm:w-52"
            >
              <option value="todas">Todas as comissões</option>
              <option value="fixa">Comissão fixa (65/35)</option>
              <option value="variavel">Comissão variável</option>
            </Select>
          </div>
        </div>

        <div className="p-4 sm:p-5">
          {carregando ? (
            <p className="animate-pulse rounded-xl border border-dashed border-cream-300 px-4 py-8 text-center text-sm text-ink-600">
              Carregando peças...
            </p>
          ) : erroCarga ? (
            <Alert tone="error" title="Erro ao carregar">
              {erroCarga}
            </Alert>
          ) : (
            <DataTable
              columns={colunas}
              rows={pecas}
              keyExtractor={(peca) => peca.id}
              emptyMessage={mensagemVazia}
              rowClassName={(peca) =>
                pecaEstaParada(peca) ? 'bg-amber-50/40' : ''
              }
            />
          )}
        </div>
      </Card>

      {formAberto ? (
        <PecaFormModal
          key={emEdicao?.id ?? 'nova'}
          peca={emEdicao}
          consignantes={consignantes}
          onClose={() => setFormAberto(false)}
          onSaved={tratarSalvo}
        />
      ) : null}

      {paraExcluir ? (
        <DeletePecaModal
          peca={paraExcluir}
          onClose={() => setParaExcluir(null)}
          onDeleted={tratarExcluida}
        />
      ) : null}
    </div>
  )
}
