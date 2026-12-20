'use client'

import { useMemo, useState, type ReactNode } from 'react'
import { Braces, Building2, Download, Search, UserRound, Users } from 'lucide-react'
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

const KIND_LABEL: Record<string, string> = {
  person: 'человек',
  org: 'клиника',
  unknown: 'не определено',
  empty: 'без ФИО',
}

const KIND_TONE: Record<string, string> = {
  person: 'text-ok',
  org: 'text-warn',
  unknown: 'text-muted-foreground',
  empty: 'text-muted-foreground',
}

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

function Secret({
  value,
}: {
  value: string | null | undefined
}) {
  const [open, setOpen] = useState(false)
  if (!value) {
    return <span className="text-muted-foreground/50">null</span>
  }
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className="text-critical">
        {open ? value : '•'.repeat(Math.min(value.length, 16))}
      </span>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="font-mono text-[10px] tracking-[0.1em] text-muted-foreground uppercase transition-colors hover:text-foreground"
      >
        {open ? 'скрыть' : 'показать'}
      </button>
    </span>
  )
}

function Field({
  label,
  children,
}: {
  label: string
  children: ReactNode
}) {
  return (
    <div className="min-w-0">
      <dt className="font-mono text-[10px] tracking-[0.12em] text-muted-foreground uppercase">
        {label}
      </dt>
      <dd className="mt-0.5 font-mono text-[12px] break-words text-foreground">
        {children}
      </dd>
    </div>
  )
}

function PersonCard({ row }: { row: PersonRow }) {
  const fio = (row.fio ?? '').trim()
  const name = (row.name ?? '').trim()
  const title = fio || name || `учётная запись ${row.id ?? ''}`
  const kind = row.kind ?? 'unknown'
  const active = row.active === '1' || row.active === 'true'

  return (
    <article className="rounded-md border border-border bg-card p-3.5">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <h3 className="font-mono text-[14px] leading-tight text-foreground">
          {title}
        </h3>
        <span className={`font-mono text-[10px] tracking-[0.12em] uppercase ${KIND_TONE[kind] ?? 'text-muted-foreground'}`}>
          {KIND_LABEL[kind] ?? kind}
        </span>
      </div>

      <p className="mt-1 font-mono text-[11px] text-muted-foreground">
        <span className="tabular-nums">id {row.id ?? '—'}</span>
        <span className="mx-1.5">·</span>
        <span className={active ? 'text-ok' : 'text-muted-foreground'}>
          {active ? 'активна' : 'не активна'}
        </span>
        {row.last_visit ? (
          <>
            <span className="mx-1.5">·</span>
            <span>визит {row.last_visit}</span>
          </>
        ) : null}
      </p>

      <dl className="mt-3 grid gap-x-5 gap-y-2.5 border-t border-border pt-3 sm:grid-cols-2">
        {row.login ? <Field label="логин">{row.login}</Field> : null}
        {row.email ? <Field label="e-mail">{row.email}</Field> : null}
        {row.phone ? <Field label="телефон">{row.phone}</Field> : null}
        {row.name && row.name !== fio ? (
          <Field label="название">{row.name}</Field>
        ) : null}
        {row.password ? (
          <Field label="пароль">
            <Secret value={row.password} />
          </Field>
        ) : null}
        {row.add_data ? <Field label="доп. данные">{row.add_data}</Field> : null}
        {row.ras_version || row.ras_news ? (
          <Field label="версии">
            {row.ras_version ? `ras ${row.ras_version}` : null}
            {row.ras_version && row.ras_news ? ' · ' : null}
            {row.ras_news ? `news ${row.ras_news}` : null}
          </Field>
        ) : null}
      </dl>
    </article>
  )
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
  const [kind, setKind] = useState<string>('all')

  const table = people.tables[active]

  const filtered = useMemo(() => {
    if (!table) return []
    const q = query.trim().toLowerCase()
    return table.rows.filter((row) => {
      if (kind !== 'all' && row.kind !== kind) return false
      if (!q) return true
      return table.columns.some((c) => (row[c] ?? '').toLowerCase().includes(q))
    })
  }, [table, query, kind])

  const users = people.tables.ks_fe_users
  const clients = people.tables.ks_client
  const admins = people.tables.ks_be_users

  const breakdown = useMemo(() => {
    const acc: Record<string, number> = {}
    for (const row of users?.rows ?? []) {
      const k = row.kind ?? 'unknown'
      acc[k] = (acc[k] ?? 0) + 1
    }
    return acc
  }, [users])

  const domains = useMemo(() => {
    const acc: Record<string, number> = {}
    for (const row of users?.rows ?? []) {
      const email = (row.email ?? '').trim().toLowerCase()
      const at = email.lastIndexOf('@')
      if (at < 0) continue
      const domain = email.slice(at + 1)
      if (!domain) continue
      acc[domain] = (acc[domain] ?? 0) + 1
    }
    return Object.entries(acc)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10)
  }, [users])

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
            хеш пароля. Это <span className="text-foreground">учётные записи</span> портала, и
            среди них <span className="text-foreground">не только люди</span>: клиники тоже
            заведены как аккаунт.
          </p>
          {Object.keys(breakdown).length > 0 ? (
            <dl className="mt-3 flex flex-wrap gap-x-5 gap-y-1 border-t border-border pt-3 font-mono text-[11px]">
              {Object.entries(breakdown)
                .sort((a, b) => b[1] - a[1])
                .map(([k, n]) => (
                  <div key={k} className="flex items-baseline gap-1.5">
                    <dt className={KIND_TONE[k] ?? 'text-muted-foreground'}>
                      {KIND_LABEL[k] ?? k}
                    </dt>
                    <dd className="tabular-nums text-foreground">{n}</dd>
                  </div>
                ))}
            </dl>
          ) : null}
          {domains.length > 0 ? (
            <div className="mt-3 border-t border-border pt-3">
              <div className="font-mono text-[10px] tracking-[0.12em] text-muted-foreground uppercase">
                почты по доменам
              </div>
              <ul className="mt-1.5 space-y-1 font-mono text-[11px]">
                {domains.map(([domain, n]) => (
                  <li key={domain} className="flex items-center gap-2">
                    <span className="w-44 truncate text-foreground">{domain}</span>
                    <span className="h-1 flex-1 overflow-hidden rounded-full bg-border">
                      <span
                        className="block h-full bg-ok/70"
                        style={{
                          width: `${Math.max(
                            4,
                            Math.round((n / domains[0][1]) * 100)
                          )}%`,
                        }}
                      />
                    </span>
                    <span className="w-8 shrink-0 text-right tabular-nums text-muted-foreground">
                      {n}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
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
          <p className="mt-3 border-t border-border pt-3 font-mono text-[11px] leading-relaxed text-muted-foreground">
            Оба числа правы: 72 — реестр клиник, 436 — все аккаунты, включая аккаунты клиник.
            Пересечение объясняет, почему счёт выглядит противоречивым.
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
          <button
            type="button"
            onClick={() => {
              const blob = new Blob([JSON.stringify(people, null, 2)], {
                type: 'application/json;charset=utf-8',
              })
              const url = URL.createObjectURL(blob)
              const a = document.createElement('a')
              a.href = url
              a.download = 'edoctor-people.json'
              a.click()
              URL.revokeObjectURL(url)
            }}
            className="flex items-center gap-1.5 rounded-md border border-border px-2.5 py-1.5 font-mono text-[11px] text-muted-foreground transition-colors hover:border-ring hover:text-foreground"
          >
            <Braces className="h-3 w-3" aria-hidden />
            Всё в JSON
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

        {active === 'ks_fe_users' && Object.keys(breakdown).length > 0 ? (
          <div className="flex flex-wrap items-center gap-1 border-b border-border px-3 py-2">
            <span className="mr-1 font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              тип
            </span>
            {[
              { id: 'all', label: 'все' },
              { id: 'person', label: 'люди' },
              { id: 'org', label: 'клиники' },
            ].map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => setKind(f.id)}
                aria-pressed={kind === f.id}
                className={`rounded-md px-2 py-1 font-mono text-[11px] transition-colors ${
                  kind === f.id
                    ? 'bg-accent text-foreground'
                    : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'
                }`}
              >
                {f.label}
                <span className="ml-1.5 tabular-nums opacity-60">
                  {f.id === 'all'
                    ? users?.rows.length ?? 0
                    : breakdown[f.id] ?? 0}
                </span>
              </button>
            ))}
          </div>
        ) : null}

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
        ) : active === 'ks_fe_users' ? (
          <div className="grid max-h-[60vh] gap-2.5 overflow-auto p-3 lg:grid-cols-2">
            {filtered.map((row, index) => (
              <PersonCard key={`${row.id ?? index}`} row={row} />
            ))}
          </div>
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
                      if (column === 'kind') {
                        return (
                          <td key={column} className="px-3 py-1.5 whitespace-nowrap">
                            <span className={KIND_TONE[value ?? 'unknown'] ?? 'text-muted-foreground'}>
                              {KIND_LABEL[value ?? 'unknown'] ?? value}
                            </span>
                          </td>
                        )
                      }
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
