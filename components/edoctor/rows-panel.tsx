import { columnsOf, sampleRows } from '@/lib/edoctor'

export function RowsPanel({ table }: { table: string }) {
  const rows = sampleRows[table]
  const columns = columnsOf(table)

  if (!rows || Object.keys(rows).length === 0) {
    return (
      <div className="rounded-md border border-dashed border-border p-6 text-center font-mono text-[12px] text-muted-foreground">
        Выборка строк для <span className="text-foreground">{table}</span> не выполнялась.
        <br />
        Запустите <span className="text-ok">phaseC.py {table}</span>, чтобы извлечь значения.
      </div>
    )
  }

  const rowKeys = Object.keys(rows).sort((a, b) => Number(a) - Number(b))

  return (
    <div className="overflow-x-auto rounded-md border border-border">
      <table className="w-full border-collapse font-mono text-[12px]">
        <thead>
          <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
            <th scope="col" className="w-12 px-3 py-2 font-normal">
              #
            </th>
            {columns.map((column) => (
              <th key={column} scope="col" className="px-3 py-2 font-normal whitespace-nowrap">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rowKeys.map((key) => (
            <tr key={key} className="border-t border-border/70 align-top hover:bg-accent/40">
              <td className="px-3 py-1.5 tabular-nums text-muted-foreground">{key}</td>
              {columns.map((column) => {
                const value = rows[key]?.[column]
                return (
                  <td
                    key={column}
                    className="max-w-[26rem] truncate px-3 py-1.5 text-foreground"
                    title={value}
                  >
                    {value === undefined || value === '' ? (
                      <span className="text-muted-foreground/50">null</span>
                    ) : (
                      value
                    )}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
