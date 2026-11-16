import Card from '../components/Card'
import PageHeader from '../components/PageHeader'
import { ReceiptIcon, TagIcon, UsersIcon, SparkIcon } from '../components/icons'

const INDICADORES = [
  {
    rotulo: 'Consignantes ativas',
    valor: '—',
    nota: 'Cadastros em consignação',
    icon: UsersIcon,
  },
  {
    rotulo: 'Peças disponíveis',
    valor: '—',
    nota: 'Prontas para venda',
    icon: TagIcon,
  },
  {
    rotulo: 'Vendas do mês',
    valor: '—',
    nota: 'Transações concluídas',
    icon: ReceiptIcon,
  },
  {
    rotulo: 'Comissões pendentes',
    valor: '—',
    nota: 'Repasses às consignantes',
    icon: SparkIcon,
  },
]

export default function DashboardPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Visão geral"
        title="Bom trabalho hoje."
        description="Um panorama do brechó. Os números reais chegam junto com os módulos comerciais."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {INDICADORES.map((indicador) => (
          <Card key={indicador.rotulo} className="p-5">
            <div className="flex items-start justify-between gap-3">
              <p className="text-xs font-medium tracking-[0.12em] text-seed-600 uppercase">
                {indicador.rotulo}
              </p>
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-cream-100 text-seed-600">
                <indicador.icon className="h-4 w-4" />
              </span>
            </div>
            <p className="mt-4 font-display text-3xl text-seed-800">
              {indicador.valor}
            </p>
            <p className="mt-1 text-xs text-ink-600">{indicador.nota}</p>
          </Card>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
        <Card>
          <h2 className="font-display text-xl text-seed-800">Próximos passos</h2>
          <p className="mt-2 text-sm leading-relaxed text-ink-600">
            A fundação está pronta. As telas de consignantes, peças e vendas
            serão preenchidas nas próximas fases, conectadas à API com
            autenticação JWT.
          </p>
          <ul className="mt-5 space-y-3 text-sm text-ink-700">
            <li className="flex items-start gap-3">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-petal-500" />
              Login real com token JWT
            </li>
            <li className="flex items-start gap-3">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-petal-500" />
              Cadastro e consulta de consignantes
            </li>
            <li className="flex items-start gap-3">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-petal-500" />
              Catálogo de peças com fotos otimizadas
            </li>
          </ul>
        </Card>

        <Card className="bg-seed-800 text-cream-100">
          <p className="text-[0.62rem] tracking-[0.2em] text-petal-300 uppercase">
            Identidade
          </p>
          <p className="mt-3 font-display text-2xl leading-snug">
            “Elegância no que já foi vivido.”
          </p>
          <p className="mt-4 text-sm leading-relaxed text-cream-100/70">
            A base visual provisória usa dourado girassol, creme e marrom café
            para um painel sóbrio, moderno e acolhedor.
          </p>
        </Card>
      </div>
    </div>
  )
}
