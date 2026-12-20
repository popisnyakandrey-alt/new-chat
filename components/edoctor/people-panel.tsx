'use client'

import { useMemo, useState } from 'react'
import { Building2, Download, Search, UserRound, Users } from 'lucide-react'
import peopleRaw from '@/data/edoctor/people.json'

type PersonRow = Record<string, string | null>

type PeopleTable = {
  label: string
  columns: string[]
  total: number
  extracted: number
  complete: boolean
  rows: PersonRow[]
}

type PeopleDump = {
  generatedAt: string
  tables: Record<string, PeopleTable>
}

const people = peopleRaw as PeopleDump

const TABLE_ORDER = [
  'ks_fe_users',
  'ks_client',
  'ks_be_users',
  'ks_be_sessions',
  'ks_fe_user_param_vals',
  'ks_fe_user_param_vars',
  'ks_spam',
  'ks_poll_answer',
  'ks_poll_ip',
  'ks_poll',
  'ks_fe_groups',
  'ks_fe_permissions',
  'ks_fe_groups2permissions',
  'ks_be_groups',
  'ks_be_permissions',
]

function toCsv(table: PeopleTable): string {
  const escape = (v: string | null) => {
    const s = v ?? ''
    return /[";\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
  }
  const lines = [table.columns.join(';')]
  for (const row of table.rows) {
    lines.push(table.columns.map((c) => escape(row[c])).join(';'))
  }
  return lines.join('\n')
}

function Stat({
  icon: Icon,
  label,
  value,
  hint,
  accent = false,
}: {
  icon: typeof Users
  label: string
  value: string | number
  hint?: string
  accent?: boolean
}) {
  return (
    <div className="rounded-md border border-border bg-card px-3.5 py-3">
      <div className="flex items-center gap-1.5 font-mono text-[10px] tracking-[0.12em] text-muted-foreground uppercase">
        <Icon className="h-3 w-3" aria-hidden />
        {label}
      </div>
      <div
        className={`mt-1 font-mono text-[22px] leading-none tabular-nums ${
          accent ? 'text-ok' : 'text-foreground'
        }`}
      >
        {value}
      </div>
      {hint ? (
        <div className="mt-1.5 font-mono text-[10px] leading-snug text-muted-foreground">
          {hint}
        </div>
      ) : null}
    </div>
  )
}

export function PeoplePanel() {
  const available = TABLE_ORDER.filter((t) => people.tables[t])
  const [active, setActive] = useState<string>(() => available[0] ?? '')
  const [query, setQuery] = useState('')

  const table = people.tables[active]

  const filtered = useMemo(() => {
    if (!table) return []
    const q = query.trim().toLowerCase()
    if (!q) return table.rows
    return table.rows.filter((row) =>
      table.columns.some((c) => (row[c] ?? '').toLowerCase().includes(q))
    )
  }, [table, query])

  const users = people.tables.ks_fe_users
  const clients = people.tables.ks_client
  const admins = people.tables.ks_be_users

  const extractedTotal = Object.values(people.tables).reduce(
    (n, t) => n + t.extracted,
    0
  )
  const expectedTotal = Object.values(people.tables).reduce((n, t) => n + t.total, 0)

  if (!table) {
    return (
      <div className="rounded-md border border-dashed border-border p-6 text-center font-mono text-[12px] text-muted-foreground">
        Данные о людях ещё не собраны.
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <section className="grid gap-3 lg:grid-cols-2">
        <div className="rounded-md border border-border bg-card p-4">
          <div className="flex items-center gap-2 font-mono text-[11px] tracking-[0.1em] text-ok uppercase">
            <UserRound className="h-3.5 w-3.5" aria-hidden />
            люди
          </div>
          <p className="mt-2 font-mono text-[12px] leading-relaxed text-foreground">
            <span className="text-ok">{users?.total ?? 0}</span> записей в{' '}
            <span className="text-foreground">ks_fe_users</span> — ФИО, e-mail, телефон, логин,
            хеш пароля. Это <span className="text-foreground">человеческие учётные записи</span>{' '}
            портала: врачи, пациенты и организации, заведённые как аккаунт.
          </p>
        </div>
        <div className="rounded-md border border-border bg-card p-4">
          <div className="flex items-center gap-2 font-mono text-[11px] tracking-[0.1em] text-muted-foreground uppercase">
            <Building2 className="h-3.5 w-3.5" aria-hidden />
            организации
          </div>
          <p className="mt-2 font-mono text-[12px] leading-relaxed text-foreground">
            <span className="text-foreground">{clients?.total ?? 0}</span> записей в{' '}
            <span className="text-foreground">ks_client</span> — это{' '}
            <span className="text-foreground">клиники</span>: учреждения здравоохранения, которые
            являются клиентами системы. К людям они отношения не имеют.
          </p>
        </div>
      </section>

      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat
          icon={Users}
          label="учётных записей"
          value={users?.total ?? 0}
          hint="ks_fe_users — люди"
          accent
        />
        <Stat
          icon={Building2}
          label="клиник"
          value={clients?.total ?? 0}
          hint="ks_client — организации"
        />
        <Stat
          icon={UserRound}
          label="админов"
          value={admins?.total ?? 0}
          hint="ks_be_users — пароли открытым текстом"
        />
        <Stat
          icon={Users}
          label="извлечено строк"
          value={`${extractedTotal}/${expectedTotal}`}
          hint={`снимок ${new Date(people.generatedAt).toLocaleString('ru-RU')}`}
        />
      </section>

      <section className="rounded-md border border-border bg-card">
        <div className="flex flex-wrap items-center gap-2 border-b border-border px-3 py-2.5">
          <label htmlFor="people-search" className="sr-only">
            Поиск по людям
          </label>
          <div className="relative flex min-w-[14rem] flex-1 items-center">
            <Search
              className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-muted-foreground"
              aria-hidden
            />
            <input
              id="people-search"
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="ФИО, e-mail, телефон, логин…"
              className="w-full rounded-md border border-input bg-background py-1.5 pl-8 pr-3 font-mono text-[12px] text-foreground placeholder:text-muted-foreground/60 focus:border-ring focus:outline-none"
            />
          </div>
          <span
            aria-live="polite"
            className="font-mono text-[11px] tabular-nums text-muted-foreground"
          >
            {filtered.length} / {table.rows.length}
          </span>
          <button
            type="button"
            onClick={() => {
              const blob = new Blob([toCsv(table)], { type: 'text/csv;charset=utf-8' })
              const url = URL.createObjectURL(blob)
              const a = document.createElement('a')
              a.href = url
              a.download = `${active}.csv`
              a.click()
              URL.revokeObjectURL(url)
            }}
            className="flex items-center gap-1.5 rounded-md border border-border px-2.5 py-1.5 font-mono text-[11px] text-muted-foreground transition-colors hover:border-ring hover:text-foreground"
          >
            <Download className="h-3 w-3" aria-hidden />
            CSV
          </button>
        </div>

        <nav aria-label="Таблицы с людьми" className="flex flex-wrap gap-1 border-b border-border px-3 py-2">
          {available.map((key) => {
            const t = people.tables[key]
            const isActive = key === active
            return (
              <button
                key={key}
                type="button"
                onClick={() => setActive(key)}
                aria-current={isActive ? 'true' : undefined}
                className={`rounded-md px-2 py-1 font-mono text-[11px] transition-colors ${
                  isActive
                    ? 'bg-accent text-foreground'
                    : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'
                }`}
              >
                {t.label}
                <span className="ml-1.5 tabular-nums opacity-60">
                  {t.extracted}/{t.total}
                </span>
              </button>
            )
          })}
        </nav>

        {!table.complete ? (
          <div className="flex items-center gap-3 border-b border-border bg-critical-dim/40 px-3 py-2">
            <div className="h-1 w-32 overflow-hidden rounded-full bg-border">
              <div
                className="h-full bg-warn"
                style={{
                  width: `${table.total ? Math.round((table.extracted / table.total) * 100) : 0}%`,
                }}
              />
            </div>
            <span className="font-mono text-[11px] text-warn">
              извлечено {table.extracted} из {table.total} строк — вытяжка идёт
            </span>
          </div>
        ) : null}

        {filtered.length === 0 ? (
          <p className="px-3 py-6 text-center font-mono text-[12px] text-muted-foreground">
            Ничего не найдено.
          </p>
        ) : (
          <div className="max-h-[60vh] overflow-auto">
            <table className="w-full border-collapse font-mono text-[12px]">
              <thead className="sticky top-0 z-10">
                <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase backdrop-blur">
                  {table.columns.map((column) => (
                    <th key={column} scope="col" className="px-3 py-2 font-normal whitespace-nowrap">
                      {column}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map((row, index) => (
                  <tr
                    key={`${row.id ?? index}`}
                    className="border-t border-border/70 align-top hover:bg-accent/40"
                  >
                    {table.columns.map((column) => {
                      const value = row[column]
                      const isSecret =
                        column === 'password' ||
                        column === 'password_hash' ||
                        column === 'sid'
                      return (
                        <td
                          key={column}
                          className={`max-w-[24rem] truncate px-3 py-1.5 ${
                            isSecret ? 'text-critical' : 'text-foreground'
                          }`}
                          title={value ?? ''}
                        >
                          {value === undefined || value === null || value === '' ? (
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
        )}
      </section>
    </div>
  )
}
