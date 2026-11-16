import Button from '../components/Button'
import EmptyState from '../components/EmptyState'
import PageHeader from '../components/PageHeader'
import { ReceiptIcon } from '../components/icons'

export default function VendasPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="PDV"
        title="Vendas"
        description="Registro de vendas com split de comissões e formas de pagamento — tudo em centavos, sem arredondamentos perdidos."
        actions={<Button disabled>Nova venda</Button>}
      />

      <EmptyState
        icon={<ReceiptIcon className="h-5 w-5" />}
        title="Nenhuma venda registrada"
        description="O caixa do brechó será implementado na próxima fase, com seleção de peças disponíveis e pagamento múltiplo."
      />
    </div>
  )
}
