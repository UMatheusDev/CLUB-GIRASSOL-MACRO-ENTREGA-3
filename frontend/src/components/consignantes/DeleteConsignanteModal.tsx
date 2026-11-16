import { useState } from 'react'

import type { Consignante } from '../../services/consignantes'
import { excluirConsignante } from '../../services/consignantes'
import { getApiErrorMessage } from '../../services/apiError'
import Alert from '../Alert'
import Button from '../Button'
import Modal from '../Modal'

interface DeleteConsignanteModalProps {
  consignante: Consignante
  onClose: () => void
  onDeleted: (mensagem: string) => void
}

export default function DeleteConsignanteModal({
  consignante,
  onClose,
  onDeleted,
}: DeleteConsignanteModalProps) {
  const [error, setError] = useState<string | null>(null)
  const [excluindo, setExcluindo] = useState(false)

  async function handleDelete() {
    setExcluindo(true)
    setError(null)

    try {
      await excluirConsignante(consignante.id)
      onDeleted(`Consignante "${consignante.nome}" excluída com sucesso.`)
    } catch (erro) {
      setError(
        getApiErrorMessage(erro, 'Não foi possível excluir a consignante.'),
      )
    } finally {
      setExcluindo(false)
    }
  }

  return (
    <Modal
      open
      title="Excluir consignante"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={excluindo}>
            Cancelar
          </Button>
          <Button variant="danger" onClick={handleDelete} disabled={excluindo}>
            {excluindo ? 'Excluindo...' : 'Excluir'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <p className="leading-relaxed">
          Tem certeza de que deseja excluir{' '}
          <span className="font-medium text-seed-800">{consignante.nome}</span>?
          Esta ação não pode ser desfeita.
        </p>
        <p className="text-xs text-ink-600">
          Consignantes com peças cadastradas não podem ser excluídas (RN-05).
        </p>

        {error ? (
          <Alert tone="error" title="Exclusão bloqueada">
            {error}
          </Alert>
        ) : null}
      </div>
    </Modal>
  )
}
