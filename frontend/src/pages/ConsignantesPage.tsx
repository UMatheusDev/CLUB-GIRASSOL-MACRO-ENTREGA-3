import axios from 'axios'
import { useEffect, useState } from 'react'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Card from '../components/Card'
import DataTable, { type Column } from '../components/DataTable'
import Input from '../components/Input'
import PageHeader from '../components/PageHeader'
import { SearchIcon } from '../components/icons'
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
      render: (consignante) => (
        <span className="tabular-nums">{consignante.cpf}</span>
      ),
    },
    {
      key: 'telefone',
      header: 'Telefone',
      render: (consignante) => consignante.telefone || '—',
    },
    {
      key: 'email',
      header: 'E-mail',
      render: (consignante) => consignante.email || '—',
    },
    {
      key: 'acoes',
      header: 'Ações',
      className: 'text-right',
      render: (consignante) => (
        <div className="flex justify-end gap-1">
          <Button
            variant="ghost"
            className="px-2 py-1 text-xs"
            onClick={() => abrirEdicao(consignante)}
          >
            Editar
          </Button>
          <Button
            variant="ghost"
            className="px-2 py-1 text-xs text-rose-700 hover:bg-rose-50 hover:text-rose-800"
            onClick={() => setParaExcluir(consignante)}
          >
            Excluir
          </Button>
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
