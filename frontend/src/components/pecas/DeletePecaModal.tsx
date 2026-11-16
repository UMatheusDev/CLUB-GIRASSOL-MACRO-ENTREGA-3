import { useState } from 'react'

import type { Peca } from '../../services/pecas'
import { excluirPeca } from '../../services/pecas'
import { getApiErrorMessage } from '../../services/apiError'
import { formatarMoeda } from '../../utils/money'
import Alert from '../Alert'
import Button from '../Button'
import Modal from '../Modal'

interface DeletePecaModalProps {
  peca: Peca
  onClose: () => void
  onDeleted: (mensagem: string) => void
}

export default function DeletePecaModal({
  peca,
  onClose,
  onDeleted,
}: DeletePecaModalProps) {
  const [error, setError] = useState<string | null>(null)
  const [excluindo, setExcluindo] = useState(false)

  async function handleDelete() {
    setExcluindo(true)
    setError(null)

    try {
      await excluirPeca(peca.id)
      onDeleted(`Peça ${peca.codigo} excluída com sucesso.`)
    } catch (erro) {
      setError(getApiErrorMessage(erro, 'Não foi possível excluir a peça.'))
    } finally {
      setExcluindo(false)
    }
  }

  return (
    <Modal
      open
      title="Excluir peça"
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
          Tem certeza de que deseja excluir a peça{' '}
          <span className="font-medium text-seed-800">{peca.codigo}</span>
          {peca.descricao ? ` — ${peca.descricao}` : ''} (
          {formatarMoeda(peca.valor_venda)})?
        </p>
        <p className="text-xs text-ink-600">
          Peças com vendas associadas não podem ser excluídas (RN-04).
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
