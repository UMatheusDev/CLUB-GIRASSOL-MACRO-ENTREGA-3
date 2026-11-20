import { useState } from 'react'

import type { Venda } from '../../services/vendas'
import { excluirVenda } from '../../services/vendas'
import { getApiErrorMessage } from '../../services/apiError'
import { formatarMoeda } from '../../utils/money'
import Alert from '../Alert'
import Button from '../Button'
import Modal from '../Modal'

interface DeleteVendaModalProps {
  venda: Venda
  onClose: () => void
  onDeleted: (mensagem: string) => void
}

export default function DeleteVendaModal({
  venda,
  onClose,
  onDeleted,
}: DeleteVendaModalProps) {
  const [erro, setErro] = useState<string | null>(null)
  const [excluindo, setExcluindo] = useState(false)
  const grupoCurto = `${venda.identificador_grupo.slice(0, 8)}…`

  async function confirmarExclusao() {
    setExcluindo(true)
    setErro(null)

    try {
      await excluirVenda(venda.id)
      const totalPecas = venda.itens.length
      onDeleted(
        `Venda ${venda.identificador_grupo.slice(0, 8)} excluída. ` +
          `${totalPecas} peça${totalPecas === 1 ? '' : 's'} ` +
          `${totalPecas === 1 ? 'voltou' : 'voltaram'} a ficar disponível` +
          `${totalPecas === 1 ? '' : 'is'}.`,
      )
    } catch (error) {
      setErro(
        getApiErrorMessage(
          error,
          'Não foi possível excluir a venda. Nenhum dado foi alterado.',
        ),
      )
    } finally {
      setExcluindo(false)
    }
  }

  return (
    <Modal
      open
      title="Excluir venda"
      onClose={fecharSePermitido(onClose, excluindo)}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={excluindo}>
            Cancelar
          </Button>
          <Button
            variant="danger"
            onClick={confirmarExclusao}
            disabled={excluindo}
            className="whitespace-nowrap tracking-normal"
          >
            {excluindo ? 'Excluindo...' : 'Sim, excluir venda'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Alert tone="error" title="Atenção: ação irreversível">
          A venda, seus itens e pagamentos serão removidos permanentemente. As
          peças envolvidas voltarão ao status <strong>Disponível</strong>.
        </Alert>

        <dl className="grid grid-cols-2 gap-x-4 gap-y-2 rounded-xl border border-cream-200 bg-cream-50 px-4 py-3 text-sm">
          <dt className="text-ink-600">Grupo</dt>
          <dd
            className="truncate text-right font-mono text-xs text-seed-800"
            title={venda.identificador_grupo}
          >
            {grupoCurto}
          </dd>
          <dt className="text-ink-600">Valor</dt>
          <dd className="text-right font-medium text-seed-800">
            {formatarMoeda(venda.valor_total)}
          </dd>
          <dt className="text-ink-600">Peças</dt>
          <dd className="text-right text-seed-800">{venda.itens.length}</dd>
          <dt className="text-ink-600">Pagamentos</dt>
          <dd className="text-right text-seed-800">
            {venda.pagamentos.length}
          </dd>
        </dl>

        {erro ? (
          <Alert tone="error" title="Exclusão não concluída">
            {erro}
          </Alert>
        ) : null}
      </div>
    </Modal>
  )
}

function fecharSePermitido(onClose: () => void, bloqueado: boolean) {
  return () => {
    if (!bloqueado) onClose()
  }
}
