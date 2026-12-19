'use client'

import { useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import { schema } from '@/lib/edoctor'

type Props = {
  selected: string
  onSelect: (table: string) => void
}

type Sort = 'name' | 'rows'

export function TableIndex({ selected, onSelect }: Props) {
  const [query, setQuery] = useState('')
  const [sort, setSort] = useState<Sort>('name')

  const tables = useMemo(() => {
    const q = query.trim().toLowerCase()
    const all = Object.keys(schema).filter((t) => !q || t.toLowerCase().includes(q))
    if (sort === 'rows') {
      all.sort((a, b) => (schema[b]?.rows ?? 0) - (schema[a]?.rows ?? 0) || a.localeCompare(b))
    } else {
      all.sort((a, b) => a.localeCompare(b))
    }
    return all
  }, [query, sort])

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="border-b border-border p-3">
        <div className="relative">
          <Search
            className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground"
            aria-hidden
          />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="фильтр по имени таблицы"
            aria-label="Фильтр по имени таблицы"
            className="h-8 w-full rounded-md border border-border bg-secondary pr-2 pl-8 font-mono text-[12px] text-foreground placeholder:text-muted-foreground focus:border-ok focus:outline-none"
          />
        </div>

        <div className="mt-2 flex items-center justify-between gap-2">
          <p className="font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
            {tables.length} / {Object.keys(schema).length} таблиц
          </p>
          <div className="flex gap-1" role="group" aria-label="Сортировка">
            {(
              [
                ['name', 'имя'],
                ['rows', 'строки'],
              ] as Array<[Sort, string]>
            ).map(([id, label]) => (
              <button
                key={id}
                type="button"
                onClick={() => setSort(id)}
                aria-pressed={sort === id}
                className={`rounded-sm px-1.5 py-0.5 font-mono text-[10px] tracking-[0.1em] uppercase transition-colors ${
                  sort === id
                    ? 'bg-accent text-foreground'
                    : 'text-muted-foreground hover:text-foreground'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <nav aria-label="Таблицы базы данных" className="min-h-0 flex-1 overflow-y-auto">
        <ul>
          {tables.map((table) => {
            const rows = schema[table]?.rows
            const active = table === selected
            return (
              <li key={table}>
                <button
                  type="button"
                  onClick={() => onSelect(table)}
                  aria-current={active ? 'true' : undefined}
                  className={`flex w-full items-center justify-between gap-2 border-l-2 px-3 py-1.5 text-left font-mono text-[12px] transition-colors ${
                    active
                      ? 'border-l-ok bg-accent text-foreground'
                      : 'border-l-transparent text-muted-foreground hover:bg-accent/60 hover:text-foreground'
                  }`}
                >
                  <span className="truncate">{table}</span>
                  <span
                    className={`shrink-0 tabular-nums ${
                      rows ? 'text-foreground' : 'text-muted-foreground/60'
                    }`}
                  >
                    {rows ?? '—'}
                  </span>
                </button>
              </li>
            )
          })}
          {tables.length === 0 && (
            <li className="px-3 py-4 font-mono text-[12px] text-muted-foreground">
              совпадений нет
            </li>
          )}
        </ul>
      </nav>
    </div>
  )
}
