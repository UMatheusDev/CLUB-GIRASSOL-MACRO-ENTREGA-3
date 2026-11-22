import type { ReactNode } from 'react'

export interface Column<T> {
  key: string
  header: string
  render?: (row: T) => ReactNode
  className?: string
  headerClassName?: string
}

interface DataTableProps<T> {
  columns: Column<T>[]
  rows: T[]
  keyExtractor: (row: T) => string | number
  emptyMessage?: string
  rowClassName?: (row: T) => string
  compact?: boolean
}

export default function DataTable<T>({
  columns,
  rows,
  keyExtractor,
  emptyMessage = 'Nenhum registro encontrado.',
  rowClassName,
  compact = false,
}: DataTableProps<T>) {
  const cellX = compact ? 'px-2' : 'px-3'
  if (rows.length === 0) {
    return (
      <p className="rounded-xl border border-dashed border-cream-300 px-4 py-8 text-center text-sm text-ink-600">
        {emptyMessage}
      </p>
    )
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-cream-200">
            {columns.map((column) => (
              <th
                key={column.key}
                scope="col"
                className={[
                  cellX,
                  'py-3 text-xs font-medium tracking-[0.12em] text-seed-600 uppercase',
                  column.headerClassName,
                ]
                  .filter(Boolean)
                  .join(' ')}
              >
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={keyExtractor(row)}
              className={[
                'border-b border-cream-100 last:border-0 hover:bg-cream-50',
                rowClassName ? rowClassName(row) : '',
              ]
                .filter(Boolean)
                .join(' ')}
            >
              {columns.map((column) => (
                <td
                  key={column.key}
                  className={[cellX, 'py-3 align-middle', column.className]
                    .filter(Boolean)
                    .join(' ')}
                >
                  {column.render ? column.render(row) : null}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
