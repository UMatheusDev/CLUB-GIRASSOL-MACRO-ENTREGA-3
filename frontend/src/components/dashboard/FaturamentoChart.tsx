import type { FaturamentoMes } from '../../services/dashboard'
import { formatarMoeda } from '../../utils/money'
import Card from '../Card'

interface FaturamentoChartProps {
  dados: FaturamentoMes[]
}

function rotuloMes(chave: string): string {
  const [ano, mes] = chave.split('-').map(Number)
  if (!ano || !mes) return chave
  const rotulo = new Date(ano, mes - 1, 1)
    .toLocaleDateString('pt-BR', { month: 'short' })
    .replace('.', '')
  return rotulo.charAt(0).toUpperCase() + rotulo.slice(1)
}

export default function FaturamentoChart({ dados }: FaturamentoChartProps) {
  const maiorReal = Math.max(...dados.map((item) => item.faturamento), 0)
  const maior = Math.max(maiorReal, 1)
  const acumulado = dados.reduce((total, item) => total + item.faturamento, 0)

  return (
    <Card className="p-0">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-cream-200 px-5 py-4">
        <div>
          <h2 className="font-display text-lg text-seed-800">
            Faturamento · últimos 12 meses
          </h2>
          <p className="text-xs text-ink-600">
            Vendas concluídas, consolidadas por mês.
          </p>
        </div>
        <div className="text-right">
          <p className="text-[0.62rem] tracking-[0.14em] text-seed-600 uppercase">
            Acumulado
          </p>
          <p className="font-display text-xl text-seed-800">
            {formatarMoeda(acumulado)}
          </p>
        </div>
      </div>

      <div className="px-5 pt-6 pb-5">
        <div className="relative">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-x-0 top-0 bottom-8 flex flex-col justify-between"
          >
            {[0, 1, 2, 3].map((linha) => (
              <span key={linha} className="border-t border-dashed border-cream-200" />
            ))}
          </div>

          <div
            className="relative flex h-56 items-end gap-1.5 sm:gap-2"
            role="img"
            aria-label={`Gráfico de faturamento dos últimos 12 meses, total ${formatarMoeda(acumulado)}`}
          >
            {dados.map((item) => {
              const altura =
                item.faturamento > 0
                  ? Math.max((item.faturamento / maior) * 100, 4)
                  : 0
              const rotulo = rotuloMes(item.mes)

              return (
                <div
                  key={item.mes}
                  className="group flex h-full flex-1 flex-col justify-end"
                >
                  <div
                    title={`${rotulo} · ${formatarMoeda(item.faturamento)}`}
                    className={[
                      'w-full rounded-t-md transition-all duration-300',
                      item.faturamento > 0
                        ? 'bg-gradient-to-t from-petal-600 to-petal-300 group-hover:from-seed-700 group-hover:to-petal-500'
                        : 'h-[2px] bg-cream-300',
                    ].join(' ')}
                    style={
                      altura > 0 ? { height: `${altura}%` } : undefined
                    }
                  />
                  <span className="mt-2 block text-center text-[0.6rem] text-ink-600">
                    {rotulo}
                  </span>
                </div>
              )
            })}
          </div>
        </div>

        <div className="mt-4 flex items-center justify-between text-[0.65rem] text-ink-600">
          <span>Maior mês: {formatarMoeda(maiorReal)}</span>
          <span>Passe o mouse sobre as barras para ver os valores.</span>
        </div>
      </div>
    </Card>
  )
}
