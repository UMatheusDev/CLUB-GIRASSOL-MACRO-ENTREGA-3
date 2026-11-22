import axios from 'axios'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Card from '../components/Card'
import DataTable, { type Column } from '../components/DataTable'
import Input from '../components/Input'
import PageHeader from '../components/PageHeader'
import { ReceiptIcon, SearchIcon, TagIcon } from '../components/icons'
import ConsignanteFormModal from '../components/consignantes/ConsignanteFormModal'
import DeleteConsignanteModal from '../components/consignantes/DeleteConsignanteModal'
import { listarConsignantes, type Consignante } from '../services/consignantes'
import { getApiErrorMessage } from '../services/apiError'

export default function ConsignantesPage() {
  const [consignantes, setConsignantes] = useState<Consignante[]>([])
  const [busca, setBusca] = useState('')
  const [versao, setVersao] = useState(0)
  const [carregando, setCarregando] = useState(true)
  const [erroCarga, setErroCarga] = useState<string | null>(null)
  const [formAberto, setFormAberto] = useState(false)
  const [emEdicao, setEmEdicao] = useState<Consignante | null>(null)
  const [paraExcluir, setParaExcluir] = useState<Consignante | null>(null)
  const [feedback, setFeedback] = useState<string | null>(null)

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

      listarConsignantes(busca.trim() || undefined, controller.signal)
        .then((dados) => {
          if (!controller.signal.aborted) setConsignantes(dados)
        })
        .catch((error: unknown) => {
          if (controller.signal.aborted || axios.isCancel(error)) return
          setErroCarga(
            getApiErrorMessage(
              error,
              'Não foi possível carregar as consignantes.',
            ),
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
  }, [busca, versao])

  function recarregar() {
    setVersao((atual) => atual + 1)
  }

  function abrirCadastro() {
    setEmEdicao(null)
    setFormAberto(true)
  }

  function abrirEdicao(consignante: Consignante) {
    setEmEdicao(consignante)
    setFormAberto(true)
  }

  function tratarSalvo(mensagem: string) {
    setFormAberto(false)
    setEmEdicao(null)
    setFeedback(mensagem)
    recarregar()
  }

  function tratarExcluido(mensagem: string) {
    setParaExcluir(null)
    setFeedback(mensagem)
    recarregar()
  }

  const colunas: Column<Consignante>[] = [
    {
      key: 'nome',
      header: 'Nome',
      render: (consignante) => (
        <span className="font-medium text-seed-800">{consignante.nome}</span>
      ),
    },
    {
      key: 'cpf',
      header: 'CPF',
      className: 'whitespace-nowrap',
      render: (consignante) => (
        <span className="tabular-nums">{consignante.cpf}</span>
      ),
    },
    {
      key: 'telefone',
      header: 'Telefone',
      className: 'whitespace-nowrap',
      render: (consignante) => consignante.telefone || '—',
    },
    {
      key: 'email',
      header: 'E-mail',
      className: 'whitespace-nowrap',
      render: (consignante) => consignante.email || '—',
    },
    {
      key: 'acoes',
      header: 'Ações',
      className: 'text-right',
      headerClassName: 'text-right',
      render: (consignante) => (
        <div className="flex flex-nowrap items-center justify-end gap-1 whitespace-nowrap sm:gap-1.5">
          <Link
            to={`/consignantes/${consignante.id}/consignacao`}
            title={`Abrir extrato de consignação de ${consignante.nome}`}
            aria-label={`Abrir extrato de consignação de ${consignante.nome}`}
            className="group inline-flex min-h-8 cursor-pointer items-center gap-1.5 rounded-full border border-petal-300 bg-cream-100 px-2.5 text-xs font-semibold text-seed-700 transition-all duration-150 hover:-translate-y-px hover:border-petal-400 hover:bg-petal-200 hover:text-seed-800 hover:shadow-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-petal-500 sm:min-h-[34px]"
          >
            <ReceiptIcon className="h-3.5 w-3.5 shrink-0 text-petal-700 transition-colors duration-150 group-hover:text-seed-700" />
            <span>Consig.</span>
          </Link>

          <Link
            to={`/consignantes/${consignante.id}/pecas`}
            title={`Ver acervo de peças de ${consignante.nome}`}
            aria-label={`Ver acervo de peças de ${consignante.nome}`}
            className="group inline-flex min-h-8 cursor-pointer items-center gap-1.5 rounded-full border border-cream-300 bg-white px-2.5 text-xs font-semibold text-seed-700 transition-all duration-150 hover:-translate-y-px hover:border-seed-800 hover:bg-seed-800 hover:text-cream-50 hover:shadow-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-petal-500 sm:min-h-[34px]"
          >
            <TagIcon className="h-3.5 w-3.5 shrink-0 text-seed-600 transition-colors duration-150 group-hover:text-petal-300" />
            <span>Peças</span>
          </Link>

          <span
            aria-hidden="true"
            className="mx-0.5 h-[18px] w-px shrink-0 bg-cream-300"
          />

          <button
            type="button"
            title={`Editar ${consignante.nome}`}
            aria-label={`Editar ${consignante.nome}`}
            onClick={() => abrirEdicao(consignante)}
            className="inline-flex min-h-8 cursor-pointer items-center justify-center rounded-full px-2.5 text-xs font-medium text-seed-600 transition-colors duration-150 hover:bg-cream-100 hover:text-seed-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-petal-500 sm:min-h-[34px]"
          >
            Editar
          </button>

          <button
            type="button"
            title={`Excluir ${consignante.nome}`}
            aria-label={`Excluir ${consignante.nome}`}
            onClick={() => setParaExcluir(consignante)}
            className="inline-flex min-h-8 cursor-pointer items-center justify-center rounded-full px-2.5 text-xs font-medium text-danger-600 transition-colors duration-150 hover:bg-danger-600/10 hover:text-danger-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-danger-600 sm:min-h-[34px]"
          >
            Excluir
          </button>
        </div>
      ),
    },
  ]

  const mensagemVazia = busca
    ? 'Nenhuma consignante encontrada para esta busca.'
    : 'Nenhuma consignante cadastrada ainda.'

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Pessoas"
        title="Consignantes"
        description="Quem confia suas peças ao Club Girassol. Cadastre, atualize e consulte contatos."
        actions={<Button onClick={abrirCadastro}>Nova consignante</Button>}
      />

      {feedback ? (
        <Alert tone="success" onClose={() => setFeedback(null)}>
          {feedback}
        </Alert>
      ) : null}

      <Card className="p-0">
        <div className="border-b border-cream-200 p-4 sm:p-5">
          <div className="relative max-w-md">
            <SearchIcon className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-ink-600/60" />
            <Input
              hideLabel
              label="Buscar consignante"
              placeholder="Buscar por nome, CPF ou e-mail"
              value={busca}
              onChange={(event) => setBusca(event.target.value)}
              className="pl-10"
            />
          </div>
        </div>

        <div className="p-4 sm:p-5">
          {carregando ? (
            <p className="animate-pulse rounded-xl border border-dashed border-cream-300 px-4 py-8 text-center text-sm text-ink-600">
              Carregando consignantes...
            </p>
          ) : erroCarga ? (
            <Alert tone="error" title="Erro ao carregar">
              {erroCarga}
            </Alert>
          ) : (
            <DataTable
              columns={colunas}
              rows={consignantes}
              keyExtractor={(consignante) => consignante.id}
              emptyMessage={mensagemVazia}
            />
          )}
        </div>
      </Card>

      {formAberto ? (
        <ConsignanteFormModal
          key={emEdicao?.id ?? 'nova'}
          consignante={emEdicao}
          onClose={() => setFormAberto(false)}
          onSaved={tratarSalvo}
        />
      ) : null}

      {paraExcluir ? (
        <DeleteConsignanteModal
          consignante={paraExcluir}
          onClose={() => setParaExcluir(null)}
          onDeleted={tratarExcluido}
        />
      ) : null}
    </div>
  )
}
