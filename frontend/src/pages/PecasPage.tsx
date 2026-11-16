import Button from '../components/Button'
import EmptyState from '../components/EmptyState'
import PageHeader from '../components/PageHeader'
import { TagIcon } from '../components/icons'

export default function PecasPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Acervo"
        title="Peças"
        description="Roupas e acessórios disponíveis, vendidos e cancelados — com foto, medidas e comissões."
        actions={<Button disabled>Nova peça</Button>}
      />

      <EmptyState
        icon={<TagIcon className="h-5 w-5" />}
        title="O acervo começa aqui"
        description="O catálogo com filtros, upload de foto otimizada em WebP e código automático CG-#### será construído na próxima fase."
      />
    </div>
  )
}
