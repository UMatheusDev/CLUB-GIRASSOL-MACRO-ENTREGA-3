import Button from '../components/Button'
import EmptyState from '../components/EmptyState'
import PageHeader from '../components/PageHeader'
import { UsersIcon } from '../components/icons'

export default function ConsignantesPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Pessoas"
        title="Consignantes"
        description="Quem confia suas peças ao Club Girassol. Cadastro, contato e histórico em um só lugar."
        actions={<Button disabled>Nova consignante</Button>}
      />

      <EmptyState
        icon={<UsersIcon className="h-5 w-5" />}
        title="Nenhuma consignante listada ainda"
        description="A listagem, a busca por nome/CPF/e-mail e o formulário de cadastro serão implementados na próxima fase, conectados à API."
      />
    </div>
  )
}
