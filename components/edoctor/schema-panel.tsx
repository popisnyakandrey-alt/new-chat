import { columnsOf, typesOf, rowsOf } from '@/lib/edoctor'

export function SchemaPanel({ table }: { table: string }) {
  const columns = columnsOf(table)
  const types = typesOf(table)
  const rows = rowsOf(table)

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-baseline gap-x-4 gap-y-1 font-mono text-[12px]">
        <span className="text-foreground">{table}</span>
        <span className="text-muted-foreground">
          колонок: <span className="text-foreground">{columns.length}</span>
        </span>
        <span className="text-muted-foreground">
          строк: <span className="text-foreground">{rows ?? '—'}</span>
        </span>
      </div>

      <div className="overflow-hidden rounded-md border border-border">
        <table className="w-full border-collapse font-mono text-[12px]">
          <thead>
            <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              <th scope="col" className="w-14 px-3 py-2 font-normal">
                #
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Колонка
              </th>
              <th scope="col" className="w-40 px-3 py-2 font-normal">
                Тип
              </th>
            </tr>
          </thead>
          <tbody>
            {columns.map((column, i) => (
              <tr
                key={column}
                className="border-t border-border/70 transition-colors hover:bg-accent/40"
              >
                <td className="px-3 py-1.5 tabular-nums text-muted-foreground">{i + 1}</td>
                <td className="px-3 py-1.5 text-foreground">{column}</td>
                <td className="px-3 py-1.5 text-ok/80">{types[i] ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
