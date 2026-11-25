import axios from 'axios'
import { useEffect, useMemo, useState } from 'react'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Card from '../components/Card'
import Input from '../components/Input'
import PageHeader from '../components/PageHeader'
import Select from '../components/Select'
import { SearchIcon } from '../components/icons'
import DeletePecaModal from '../components/pecas/DeletePecaModal'
import PecaFormModal from '../components/pecas/PecaFormModal'
import PecaPreviewModal from '../components/pecas/PecaPreviewModal'
import PecasTable from '../components/pecas/PecasTable'
import PromocaoPecaModal from '../components/pecas/PromocaoPecaModal'
import { listarConsignantes, type Consignante } from '../services/consignantes'
import {
  listarPecas,
  type Peca,
  type StatusPeca,
  type TipoComissaoFiltro,
} from '../services/pecas'
import { getApiErrorMessage } from '../services/apiError'
import { diasEmEstoque } from '../utils/pecas'

type FiltroStatus = '' | StatusPeca

type OrdenacaoPecas =
  | 'recentes'
  | 'antigas'
  | 'paradas_30'
  | 'paradas_60'
  | 'paradas_90'

const DIAS_PARADA: Partial<Record<OrdenacaoPecas, number>> = {
  paradas_30: 30,
  paradas_60: 60,
  paradas_90: 90,
}

export default function PecasPage() {
  const [pecas, setPecas] = useState<Peca[]>([])
  const [consignantes, setConsignantes] = useState<Consignante[]>([])
  const [erroConsignantes, setErroConsignantes] = useState(false)
  const [busca, setBusca] = useState('')
  const [statusFiltro, setStatusFiltro] = useState<FiltroStatus>('')
  const [tipoComissaoFiltro, setTipoComissaoFiltro] =
    useState<TipoComissaoFiltro>('todas')
  const [ordenacao, setOrdenacao] = useState<OrdenacaoPecas>('recentes')
  const [versao, setVersao] = useState(0)
  const [carregando, setCarregando] = useState(true)
  const [erroCarga, setErroCarga] = useState<string | null>(null)
  const [formAberto, setFormAberto] = useState(false)
  const [emEdicao, setEmEdicao] = useState<Peca | null>(null)
  const [paraExcluir, setParaExcluir] = useState<Peca | null>(null)
  const [promocaoPeca, setPromocaoPeca] = useState<Peca | null>(null)
  const [previewPeca, setPreviewPeca] = useState<Peca | null>(null)
  const [feedback, setFeedback] = useState<string | null>(null)

  const nomesConsignantes = useMemo(() => {
    const mapa = new Map<number, string>()
    consignantes.forEach((consignante) => {
      mapa.set(consignante.id, consignante.nome)
    })
    return mapa
  }, [consignantes])

  const pecasExibidas = useMemo(() => {
    const limite = DIAS_PARADA[ordenacao]
    if (limite) {
      return pecas
        .map((peca) => ({ peca, dias: diasEmEstoque(peca) }))
        .filter(
          ({ peca, dias }) =>
            peca.status === 'Disponivel' && dias !== null && dias >= limite,
        )
        .sort((a, b) => (b.dias ?? 0) - (a.dias ?? 0))
        .map(({ peca }) => peca)
    }

    const tempoCadastro = (peca: Peca): number | null => {
      if (!peca.created_at) return null
      const tempo = new Date(peca.created_at).getTime()
      return Number.isNaN(tempo) ? null : tempo
    }

    return [...pecas].sort((a, b) => {
      const tempoA = tempoCadastro(a)
      const tempoB = tempoCadastro(b)
      if (tempoA === null && tempoB === null) return 0
      if (tempoA === null) return 1
      if (tempoB === null) return -1
      return ordenacao === 'recentes' ? tempoB - tempoA : tempoA - tempoB
    })
  }, [pecas, ordenacao])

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

  function tratarPromocaoSalva(mensagem: string) {
    setPromocaoPeca(null)
    setFeedback(mensagem)
    recarregar()
  }

  const filtroParada = Boolean(DIAS_PARADA[ordenacao])
  const mensagemVazia =
    busca || statusFiltro || tipoComissaoFiltro !== 'todas' || filtroParada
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

      <Card className="!p-0">
        <div className="flex flex-col gap-3 border-b border-cream-200 p-4 sm:p-5 xl:flex-row xl:items-center xl:justify-between">
          <div className="relative w-full min-w-0 xl:max-w-xs">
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
          <div className="grid gap-2 sm:grid-cols-3 xl:flex xl:shrink-0 xl:items-center">
            <Select
              hideLabel
              name="status"
              label="Filtrar por status"
              value={statusFiltro}
              onChange={(event) =>
                setStatusFiltro(event.target.value as FiltroStatus)
              }
              className="w-full xl:w-40"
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
              className="w-full xl:w-48"
            >
              <option value="todas">Todas as comissões</option>
              <option value="fixa">Comissão fixa (65/35)</option>
              <option value="variavel">Comissão variável</option>
            </Select>
            <Select
              hideLabel
              name="ordenacao"
              label="Ordenar por tempo de cadastro"
              value={ordenacao}
              onChange={(event) =>
                setOrdenacao(event.target.value as OrdenacaoPecas)
              }
              className="w-full xl:w-52"
            >
              <option value="recentes">Mais recentes primeiro</option>
              <option value="antigas">
                Mais tempo de cadastro (mais antigas primeiro)
              </option>
              <option value="paradas_30">Paradas há +30 dias</option>
              <option value="paradas_60">Paradas há +60 dias</option>
              <option value="paradas_90">Paradas há +90 dias</option>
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
            <PecasTable
              pecas={pecasExibidas}
              nomesConsignantes={nomesConsignantes}
              emptyMessage={mensagemVazia}
              onPreview={setPreviewPeca}
              onPromocao={setPromocaoPeca}
              onEditar={abrirEdicao}
              onExcluir={setParaExcluir}
            />
          )}
        </div>
      </Card>

      {previewPeca ? (
        <PecaPreviewModal
          key={previewPeca.id}
          peca={previewPeca}
          nomeConsignante={
            nomesConsignantes.get(previewPeca.consignante_id) ?? '—'
          }
          onClose={() => setPreviewPeca(null)}
          onEditar={(peca) => {
            setPreviewPeca(null)
            abrirEdicao(peca)
          }}
        />
      ) : null}

      {formAberto ? (
        <PecaFormModal
          key={emEdicao?.id ?? 'nova'}
          peca={emEdicao}
          consignantes={consignantes}
          onClose={() => setFormAberto(false)}
          onSaved={tratarSalvo}
        />
      ) : null}

      {promocaoPeca ? (
        <PromocaoPecaModal
          key={promocaoPeca.id}
          peca={promocaoPeca}
          onClose={() => setPromocaoPeca(null)}
          onSaved={tratarPromocaoSalva}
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
