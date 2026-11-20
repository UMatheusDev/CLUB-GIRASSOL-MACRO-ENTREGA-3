import { useEffect, useState, type ChangeEvent } from 'react'

import Alert from '../Alert'
import Button from '../Button'
import Input from '../Input'

interface RestoreBackupModalProps {
  arquivo: File
  restaurando: boolean
  erro: string | null
  onCancel: () => void
  onConfirm: () => void
}

const PALAVRA_CONFIRMACAO = 'RESTAURAR'

export default function RestoreBackupModal({
  arquivo,
  restaurando,
  erro,
  onCancel,
  onConfirm,
}: RestoreBackupModalProps) {
  const [confirmacao, setConfirmacao] = useState('')

  useEffect(() => {
    function aoTeclar(evento: KeyboardEvent) {
      if (evento.key === 'Escape' && !restaurando) onCancel()
    }
    document.addEventListener('keydown', aoTeclar)
    return () => document.removeEventListener('keydown', aoTeclar)
  }, [onCancel, restaurando])

  const liberado = confirmacao === PALAVRA_CONFIRMACAO && !restaurando

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Confirmar restauração do banco"
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink-900/60 p-4 backdrop-blur-sm"
    >
      <div className="w-full max-w-lg overflow-hidden rounded-3xl border-2 border-danger-600/30 bg-white shadow-2xl">
        <div className="bg-danger-600 px-6 py-5 text-white">
          <p className="text-[0.62rem] tracking-[0.2em] uppercase opacity-80">
            Ação destrutiva
          </p>
          <h2 className="mt-1 font-display text-xl">
            Substituir o banco de dados atual
          </h2>
        </div>

        <div className="space-y-4 px-6 py-5">
          <Alert tone="error" title="Todos os dados atuais serão substituídos">
            Antes de substituir, o sistema criará automaticamente um backup de
            segurança do estado atual (RN-14). Esse backup é preservado mesmo
            com a retenção de 3 arquivos.
          </Alert>

          <div className="rounded-xl border border-cream-200 bg-cream-50 px-4 py-3 text-xs">
            <p className="text-ink-600">Arquivo selecionado</p>
            <p className="mt-1 truncate font-medium text-seed-800">
              {arquivo.name}
            </p>
            <p className="text-ink-600">
              {(arquivo.size / 1024).toFixed(1).replace('.', ',')} KB
            </p>
          </div>

          <Input
            label={`Digite ${PALAVRA_CONFIRMACAO} para liberar`}
            value={confirmacao}
            onChange={(evento: ChangeEvent<HTMLInputElement>) =>
              setConfirmacao(evento.target.value)
            }
            placeholder={PALAVRA_CONFIRMACAO}
            autoComplete="off"
            autoFocus
          />

          {erro ? (
            <Alert tone="error" title="Restauração não concluída">
              {erro}
            </Alert>
          ) : null}
        </div>

        <div className="flex flex-wrap justify-end gap-3 border-t border-cream-200 bg-cream-50/70 px-6 py-4">
          <Button variant="secondary" onClick={onCancel} disabled={restaurando}>
            Cancelar
          </Button>
          <Button variant="danger" onClick={onConfirm} disabled={!liberado}>
            {restaurando ? 'Restaurando...' : 'Restaurar banco'}
          </Button>
        </div>
      </div>
    </div>
  )
}
