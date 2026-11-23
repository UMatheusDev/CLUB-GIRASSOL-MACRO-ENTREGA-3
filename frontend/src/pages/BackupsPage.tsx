import axios from 'axios'
import { useEffect, useMemo, useState, type ChangeEvent } from 'react'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Card from '../components/Card'
import DataTable, { type Column } from '../components/DataTable'
import PageHeader from '../components/PageHeader'
import RestoreBackupModal from '../components/backups/RestoreBackupModal'
import { CloudIcon, DatabaseIcon } from '../components/icons'
import {
  criarBackup,
  listarBackups,
  restaurarBackup,
  type Backup,
  type TipoBackup,
} from '../services/backups'
import { getApiErrorMessage } from '../services/apiError'
import {
  obterStatusDrive,
  sincronizarComDrive,
  type DriveStatus,
} from '../services/googleDrive'

const ROTULOS_TIPO: Record<TipoBackup, string> = {
  manual: 'Manual',
  automatico: 'Automático',
  seguranca: 'Segurança (pré-restauração)',
}

const ESTILOS_TIPO: Record<TipoBackup, string> = {
  manual: 'border-petal-300 bg-petal-200/50 text-seed-800',
  automatico: 'border-cream-300 bg-cream-100 text-seed-700',
  seguranca: 'border-rose-200 bg-rose-50 text-rose-800',
}

function formatarDataHora(iso: string): string {
  const data = new Date(iso)
  if (Number.isNaN(data.getTime())) return '—'
  return data.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function formatarTamanho(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1).replace('.', ',')} KB`
  }
  return `${(bytes / (1024 * 1024)).toFixed(2).replace('.', ',')} MB`
}

const ROTULOS_DRIVE: Record<DriveStatus['estado'], string> = {
  pronto: 'Pronto',
  sincronizando: 'Sincronizando...',
  sucesso: 'Sincronizado',
  erro: 'Erro',
  nao_configurado: 'Não configurado',
}

const ESTILOS_DRIVE: Record<DriveStatus['estado'], string> = {
  pronto: 'border-cream-300 bg-cream-100 text-seed-700',
  sincronizando: 'border-petal-300 bg-petal-200/50 text-seed-800',
  sucesso: 'border-emerald-200 bg-emerald-50 text-emerald-800',
  erro: 'border-rose-200 bg-rose-50 text-rose-800',
  nao_configurado: 'border-cream-300 bg-cream-100 text-ink-600',
}

export default function BackupsPage() {
  const [backups, setBackups] = useState<Backup[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)

  const [gerando, setGerando] = useState(false)
  const [feedback, setFeedback] = useState<string | null>(null)

  const [arquivo, setArquivo] = useState<File | null>(null)
  const [erroArquivo, setErroArquivo] = useState<string | null>(null)
  const [modalAberto, setModalAberto] = useState(false)
  const [restaurando, setRestaurando] = useState(false)
  const [erroRestauracao, setErroRestauracao] = useState<string | null>(null)

  const [driveStatus, setDriveStatus] = useState<DriveStatus | null>(null)
  const [carregandoDrive, setCarregandoDrive] = useState(true)
  const [erroDrive, setErroDrive] = useState<string | null>(null)
  const [sincronizandoDrive, setSincronizandoDrive] = useState(false)

  useEffect(() => {
    const controller = new AbortController()

    obterStatusDrive(controller.signal)
      .then((status) => {
        if (controller.signal.aborted) return
        setDriveStatus(status)
        setErroDrive(null)
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || axios.isCancel(error)) return
        setErroDrive(
          getApiErrorMessage(
            error,
            'Não foi possível consultar o status do Google Drive.',
          ),
        )
      })
      .finally(() => {
        if (!controller.signal.aborted) setCarregandoDrive(false)
      })

    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (driveStatus?.estado !== 'sincronizando') return

    const timer = setInterval(() => {
      obterStatusDrive()
        .then((status) => {
          setDriveStatus(status)
          if (status.estado !== 'sincronizando') {
            setSincronizandoDrive(false)
            setVersao((atual) => atual + 1)
          }
        })
        .catch(() => {
          /* mantém o último status enquanto tenta novamente */
        })
    }, 2500)

    return () => clearInterval(timer)
  }, [driveStatus?.estado])

  useEffect(() => {
    const controller = new AbortController()

    listarBackups(controller.signal)
      .then((dados) => {
        if (controller.signal.aborted) return
        setBackups(dados)
        setErro(null)
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || axios.isCancel(error)) return
        setErro(
          getApiErrorMessage(error, 'Não foi possível carregar os backups.'),
        )
      })
      .finally(() => {
        if (!controller.signal.aborted) setCarregando(false)
      })

    return () => controller.abort()
  }, [versao])

  useEffect(() => {
    if (!feedback) return
    const timer = setTimeout(() => setFeedback(null), 8000)
    return () => clearTimeout(timer)
  }, [feedback])

  const totalBytes = useMemo(
    () => backups.reduce((total, item) => total + item.tamanho_bytes, 0),
    [backups],
  )

  function recarregar() {
    setVersao((atual) => atual + 1)
  }

  async function gerarBackup() {
    setGerando(true)
    setErro(null)
    setFeedback(null)
    try {
      const backup = await criarBackup()
      setFeedback(`Backup criado: ${backup.nome}`)
      recarregar()
    } catch (error) {
      setErro(getApiErrorMessage(error, 'Não foi possível gerar o backup.'))
    } finally {
      setGerando(false)
    }
  }

  async function sincronizarAgora() {
    setErroDrive(null)
    setSincronizandoDrive(true)
    try {
      const resultado = await sincronizarComDrive()
      setDriveStatus(resultado.status)
    } catch (error) {
      setErroDrive(
        getApiErrorMessage(
          error,
          'Não foi possível iniciar a sincronização com o Google Drive.',
        ),
      )
      obterStatusDrive()
        .then((status) => {
          setDriveStatus(status)
          setSincronizandoDrive(status.estado === 'sincronizando')
        })
        .catch(() => setSincronizandoDrive(false))
    }
  }

  function selecionarArquivo(event: ChangeEvent<HTMLInputElement>) {
    const selecionado = event.target.files?.[0]
    if (!selecionado) return

    if (!selecionado.name.toLowerCase().endsWith('.db')) {
      setErroArquivo('Selecione um arquivo com extensão .db.')
      setArquivo(null)
      event.target.value = ''
      return
    }

    setErroArquivo(null)
    setErroRestauracao(null)
    setArquivo(selecionado)
  }

  function abrirConfirmacao() {
    if (!arquivo) return
    setErroRestauracao(null)
    setModalAberto(true)
  }

  async function confirmarRestauracao() {
    if (!arquivo) return

    setRestaurando(true)
    setErroRestauracao(null)
    try {
      const resultado = await restaurarBackup(arquivo)
      setModalAberto(false)
      setArquivo(null)
      setFeedback(
        `Banco restaurado. Backup de segurança criado: ${resultado.backup_seguranca.nome}`,
      )
      recarregar()
    } catch (error) {
      setErroRestauracao(
        getApiErrorMessage(
          error,
          'Não foi possível restaurar o banco. O estado atual foi preservado.',
        ),
      )
    } finally {
      setRestaurando(false)
    }
  }

  const colunas: Column<Backup>[] = [
    {
      key: 'nome',
      header: 'Arquivo',
      render: (backup) => (
        <span className="font-mono text-xs break-all text-seed-700">
          {backup.nome}
        </span>
      ),
    },
    {
      key: 'tipo',
      header: 'Tipo',
      render: (backup) => (
        <span
          className={[
            'inline-flex rounded-full border px-2.5 py-0.5 text-[0.65rem] font-medium whitespace-nowrap',
            ESTILOS_TIPO[backup.tipo],
          ].join(' ')}
        >
          {ROTULOS_TIPO[backup.tipo]}
        </span>
      ),
    },
    {
      key: 'criado_em',
      header: 'Criado em',
      render: (backup) => formatarDataHora(backup.criado_em),
    },
    {
      key: 'tamanho',
      header: 'Tamanho',
      className: 'text-right',
      render: (backup) => (
        <span className="tabular-nums">
          {formatarTamanho(backup.tamanho_bytes)}
        </span>
      ),
    },
  ]

  const driveRodando =
    sincronizandoDrive || driveStatus?.estado === 'sincronizando'

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Segurança de dados"
        title="Backups"
        description="Cópias seguras do banco SQLite, com retenção de 3 backups manuais e 3 automáticos e restauração protegida."
        actions={
          <Button onClick={gerarBackup} disabled={gerando}>
            {gerando ? 'Gerando...' : 'Gerar backup agora'}
          </Button>
        }
      />

      {feedback ? (
        <Alert tone="success" onClose={() => setFeedback(null)}>
          {feedback}
        </Alert>
      ) : null}

      {erro ? (
        <Alert tone="error" title="Erro" onClose={() => setErro(null)}>
          {erro}
        </Alert>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-[1.6fr_1fr]">
        <Card className="p-0">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-cream-200 px-5 py-4">
            <div>
              <h2 className="font-display text-lg text-seed-800">
                Backups locais
              </h2>
              <p className="text-xs text-ink-600">
                {backups.length} arquivo{backups.length === 1 ? '' : 's'} ·{' '}
                {formatarTamanho(totalBytes)} no total
              </p>
            </div>
            <DatabaseIcon className="h-5 w-5 text-seed-500" />
          </div>

          <div className="p-4 sm:p-5">
            {carregando ? (
              <p className="animate-pulse rounded-xl border border-dashed border-cream-300 px-4 py-8 text-center text-sm text-ink-600">
                Carregando backups...
              </p>
            ) : (
              <DataTable
                columns={colunas}
                rows={backups}
                keyExtractor={(backup) => backup.nome}
                emptyMessage="Nenhum backup encontrado. Gere o primeiro com o botão acima."
              />
            )}
          </div>
        </Card>

        <div className="space-y-4">
          <Card>
            <h2 className="font-display text-lg text-seed-800">
              Restaurar banco
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-ink-600">
              Envie um arquivo <span className="font-mono">.db</span> gerado por
              este sistema. O arquivo é validado com{' '}
              <span className="font-medium">PRAGMA integrity_check</span> antes
              de qualquer substituição.
            </p>

            <label
              htmlFor="arquivo-backup"
              className="mt-4 flex cursor-pointer flex-col items-center rounded-xl border border-dashed border-cream-300 bg-cream-50 px-4 py-6 text-center transition-colors hover:border-petal-400"
            >
              <DatabaseIcon className="h-6 w-6 text-seed-500" />
              <span className="mt-2 text-sm text-seed-700">
                {arquivo ? arquivo.name : 'Selecionar arquivo .db'}
              </span>
              <span className="mt-1 text-[0.65rem] text-ink-600">
                {arquivo
                  ? formatarTamanho(arquivo.size)
                  : 'Clique para procurar no computador'}
              </span>
            </label>
            <input
              id="arquivo-backup"
              type="file"
              accept=".db,application/octet-stream"
              onChange={selecionarArquivo}
              className="sr-only"
            />

            {erroArquivo ? (
              <p className="mt-2 text-xs text-rose-600">{erroArquivo}</p>
            ) : null}

            <Button
              variant="danger"
              fullWidth
              className="mt-4"
              disabled={!arquivo}
              onClick={abrirConfirmacao}
            >
              Restaurar banco de dados
            </Button>
          </Card>

          <Card tone="dark">
            <p className="text-[0.62rem] tracking-[0.16em] text-petal-300 uppercase">
              Como funciona
            </p>
            <ul className="mt-3 space-y-2 text-xs leading-relaxed text-cream-100/75">
              <li>
                • Backup online via API do SQLite (sem copiar arquivo aberto).
              </li>
              <li>• Retenção automática dos 3 backups mais recentes (RN-12).</li>
              <li>
                • Toda restauração cria um backup de segurança preservado
                (RN-14).
              </li>
              <li>• Restaurar substitui também usuários e senhas do banco.</li>
            </ul>
          </Card>
        </div>
      </div>

      <Card className="p-0">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-cream-200 px-5 py-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-full bg-cream-100 text-seed-600">
              <CloudIcon className="h-5 w-5" />
            </span>
            <div>
              <h2 className="font-display text-lg text-seed-800">
                Sincronização em Nuvem
              </h2>
              <p className="text-xs text-ink-600">
                Google Drive · camada adicional de backup, opcional e
                assíncrona.
              </p>
            </div>
          </div>

          {driveStatus ? (
            <span
              className={[
                'inline-flex rounded-full border px-3 py-1 text-[0.65rem] font-medium',
                ESTILOS_DRIVE[driveStatus.estado],
              ].join(' ')}
            >
              {ROTULOS_DRIVE[driveStatus.estado]}
            </span>
          ) : (
            <span className="text-xs text-ink-600">
              {carregandoDrive ? 'Consultando...' : 'Status indisponível'}
            </span>
          )}
        </div>

        <div className="grid gap-4 px-5 py-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p className="text-[0.62rem] tracking-[0.14em] text-seed-600 uppercase">
              Conexão
            </p>
            <p className="mt-1 text-sm text-ink-800">
              {driveStatus?.configurado
                ? 'Credenciais configuradas'
                : 'Não configurada'}
            </p>
            <p className="mt-0.5 text-[0.65rem] text-ink-600">
              {driveStatus?.mensagem ?? 'Verificando configuração...'}
            </p>
          </div>

          <div>
            <p className="text-[0.62rem] tracking-[0.14em] text-seed-600 uppercase">
              Último envio com sucesso
            </p>
            <p className="mt-1 text-sm text-ink-800">
              {driveStatus?.ultimo_sucesso_em
                ? formatarDataHora(driveStatus.ultimo_sucesso_em)
                : 'Nunca'}
            </p>
            <p className="mt-0.5 text-[0.65rem] text-ink-600">
              Tentativa:{' '}
              {driveStatus?.ultima_tentativa_em
                ? formatarDataHora(driveStatus.ultima_tentativa_em)
                : '—'}
            </p>
          </div>

          <div>
            <p className="text-[0.62rem] tracking-[0.14em] text-seed-600 uppercase">
              Pacote do banco
            </p>
            <p className="mt-1 truncate font-mono text-xs text-ink-800">
              {driveStatus?.banco?.nome ?? '—'}
            </p>
            <p className="mt-0.5 text-[0.65rem] text-ink-600">
              {driveStatus?.banco
                ? formatarTamanho(driveStatus.banco.tamanho_bytes)
                : 'Nenhum envio ainda'}
            </p>
          </div>

          <div>
            <p className="text-[0.62rem] tracking-[0.14em] text-seed-600 uppercase">
              Pacote de fotos
            </p>
            <p className="mt-1 text-sm text-ink-800">
              {driveStatus?.fotos
                ? `${driveStatus.fotos.enviadas} novas · ${driveStatus.fotos.ignoradas} inalteradas`
                : '—'}
            </p>
            <p className="mt-0.5 text-[0.65rem] text-ink-600">
              {driveStatus?.fotos
                ? `${driveStatus.fotos.total} locais · ${formatarTamanho(driveStatus.fotos.tamanho_bytes)}`
                : 'Nenhum envio ainda'}
            </p>
          </div>
        </div>

        {erroDrive || driveStatus?.erro ? (
          <div className="px-5 pb-4">
            <Alert tone="error" title="Falha na sincronização">
              {erroDrive ?? driveStatus?.erro}
            </Alert>
          </div>
        ) : null}

        {driveStatus && !driveStatus.configurado ? (
          <p className="px-5 pb-4 text-xs leading-relaxed text-ink-600">
            Configure <span className="font-mono">GOOGLE_DRIVE_FOLDER_ID</span>{' '}
            e as credenciais no <span className="font-mono">backend/.env</span>{' '}
            para habilitar o envio em nuvem. O sistema local continua
            funcionando normalmente sem isso.
          </p>
        ) : null}

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-cream-200 bg-cream-50/60 px-5 py-4">
          <p className="max-w-lg text-xs leading-relaxed text-ink-600">
            O banco local é sempre a fonte da verdade. Se a internet ou o Drive
            falharem, o erro fica registrado e o PDV continua operando.
          </p>
          <Button
            onClick={sincronizarAgora}
            disabled={!driveStatus?.configurado || driveRodando}
          >
            {driveRodando ? 'Sincronizando...' : 'Sincronizar agora'}
          </Button>
        </div>
      </Card>

      {modalAberto && arquivo ? (
        <RestoreBackupModal
          arquivo={arquivo}
          restaurando={restaurando}
          erro={erroRestauracao}
          onCancel={() => {
            if (!restaurando) setModalAberto(false)
          }}
          onConfirm={confirmarRestauracao}
        />
      ) : null}
    </div>
  )
}
