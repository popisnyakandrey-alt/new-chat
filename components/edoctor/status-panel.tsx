import { Activity, Clock, GitCompareArrows, Radar, Zap } from 'lucide-react'
import statusRaw from '@/data/edoctor/status.json'

type State = 'ok' | 'warn' | 'critical'

type Check = { label: string; value: string; state: State }

type Status = {
  checkedAt: string
  checkedAtLabel: string
  host: string
  serverIp: string
  note: string
  liveness: Check[]
  freshness: { label: string; value: string }[]
  drift: {
    tablesDump: number
    tablesLive: number
    rowsDump: number
    rowsLive: number
    newTables: { name: string; rows: number; note: string }[]
    changed: { table: string; dump: number; live: number; delta: number }[]
    unchanged: number
    method: string
  }
  scope: {
    schemasVisible: string[]
    otherSchemas: string
    patientLikeTables: string[]
    largestTable: { name: string; rows: number; what: string }
    humanTables: { name: string; rows: number; what: string }[]
    conclusion: string
  }
  capacity: {
    blind: { title: string; rate: string; throughput: string; million: string; verdict: string }
    admin: { title: string; rate: string; throughput: string; million: string; verdict: string }
    pagination: string
    remaining: string[]
  }
}

const status = statusRaw as Status

const STATE_CLASS: Record<State, string> = {
  ok: 'text-ok',
  warn: 'text-warn',
  critical: 'text-critical',
}

const STATE_MARK: Record<State, string> = {
  ok: '●',
  warn: '▲',
  critical: '■',
}

function Section({
  icon: Icon,
  title,
  children,
}: {
  icon: typeof Activity
  title: string
  children: React.ReactNode
}) {
  return (
    <section className="rounded-md border border-border bg-card/60">
      <div className="flex items-center gap-2 border-b border-border px-3 py-2">
        <Icon className="h-3.5 w-3.5 text-muted-foreground" aria-hidden />
        <h3 className="font-mono text-[11px] tracking-[0.16em] text-muted-foreground uppercase">
          {title}
        </h3>
      </div>
      <div className="p-3">{children}</div>
    </section>
  )
}

function Rows({ items }: { items: { label: string; value: string }[] }) {
  return (
    <dl className="divide-y divide-border/60">
      {items.map((item) => (
        <div key={item.label} className="flex flex-wrap gap-x-4 gap-y-0.5 py-1.5 font-mono text-[12px]">
          <dt className="min-w-64 text-muted-foreground">{item.label}</dt>
          <dd className="text-foreground">{item.value}</dd>
        </div>
      ))}
    </dl>
  )
}

export function StatusPanel() {
  const { drift, scope, capacity } = status

  return (
    <div className="space-y-4">
      <div className="rounded-md border border-border bg-card/60 p-3">
        <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1 font-mono text-[12px]">
          <span className="text-foreground">Проверено: {status.checkedAtLabel}</span>
          <span className="text-muted-foreground">
            цель <span className="text-foreground">{status.host}</span> ({status.serverIp})
          </span>
        </div>
        <p className="mt-2 font-mono text-[11px] leading-relaxed text-muted-foreground">
          {status.note}
        </p>
      </div>

      <Section icon={Activity} title="Живость вектора">
        <div className="overflow-hidden rounded-md border border-border">
          <table className="w-full border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="w-6 px-3 py-2 font-normal">
                  <span className="sr-only">Состояние</span>
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  Проверка
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  Результат
                </th>
              </tr>
            </thead>
            <tbody>
              {status.liveness.map((check) => (
                <tr key={check.label} className="border-t border-border/70">
                  <td className={`px-3 py-1.5 ${STATE_CLASS[check.state]}`}>
                    <span aria-hidden>{STATE_MARK[check.state]}</span>
                    <span className="sr-only">
                      {check.state === 'critical'
                        ? 'уязвимость подтверждена'
                        : check.state === 'warn'
                          ? 'замечание'
                          : 'в порядке'}
                    </span>
                  </td>
                  <td className="px-3 py-1.5 text-muted-foreground">{check.label}</td>
                  <td className="px-3 py-1.5 text-foreground">{check.value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section icon={Clock} title="Актуальность данных">
        <Rows items={status.freshness} />
      </Section>

      <Section icon={GitCompareArrows} title="Дрейф дампа и живой базы">
        <div className="flex flex-wrap gap-x-6 gap-y-2 font-mono text-[12px]">
          <span className="text-muted-foreground">
            таблицы: <span className="text-foreground">{drift.tablesDump}</span> →{' '}
            <span className="text-warn">{drift.tablesLive}</span>
          </span>
          <span className="text-muted-foreground">
            строки: <span className="text-foreground">{drift.rowsDump}</span> →{' '}
            <span className="text-warn">{drift.rowsLive}</span>
          </span>
          <span className="text-muted-foreground">
            без изменений: <span className="text-foreground">{drift.unchanged}</span> таблиц
          </span>
        </div>

        {drift.newTables.length > 0 && (
          <div className="mt-3">
            <h4 className="mb-1.5 font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              Новые таблицы
            </h4>
            <ul className="space-y-1 font-mono text-[12px]">
              {drift.newTables.map((table) => (
                <li key={table.name} className="flex flex-wrap gap-x-3">
                  <span className="text-warn">{table.name}</span>
                  <span className="text-muted-foreground">{table.rows} строк</span>
                  <span className="text-muted-foreground">{table.note}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {drift.changed.length > 0 && (
          <div className="mt-3">
            <h4 className="mb-1.5 font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              Изменившиеся таблицы
            </h4>
            <ul className="space-y-1 font-mono text-[12px]">
              {drift.changed.map((row) => (
                <li key={row.table} className="flex flex-wrap gap-x-3">
                  <span className="text-foreground">{row.table}</span>
                  <span className="text-muted-foreground">
                    {row.dump} → <span className="text-warn">{row.live}</span>
                  </span>
                  <span className="text-muted-foreground">({row.delta >= 0 ? '+' : ''}{row.delta})</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        <p className="mt-3 font-mono text-[11px] leading-relaxed text-muted-foreground">
          {drift.method}
        </p>
      </Section>

      <Section icon={Radar} title="Обхват: что вообще видно">
        <Rows
          items={[
            { label: 'Схемы, видимые пользователю БД', value: scope.schemasVisible.join(', ') },
            { label: 'Другие базы', value: scope.otherSchemas },
            { label: 'Таблицы с пациентскими данными', value: 'не найдено ни одной' },
            {
              label: 'Крупнейшая таблица',
              value: `${scope.largestTable.name} — ${scope.largestTable.rows} строк (${scope.largestTable.what})`,
            },
          ]}
        />

        <div className="mt-3 overflow-hidden rounded-md border border-border">
          <table className="w-full border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  Таблица
                </th>
                <th scope="col" className="w-24 px-3 py-2 font-normal">
                  Строк
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  Содержимое
                </th>
              </tr>
            </thead>
            <tbody>
              {scope.humanTables.map((row) => (
                <tr key={row.name} className="border-t border-border/70">
                  <td className="px-3 py-1.5 text-foreground">{row.name}</td>
                  <td className="px-3 py-1.5 tabular-nums text-muted-foreground">{row.rows}</td>
                  <td className="px-3 py-1.5 text-muted-foreground">{row.what}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <p className="mt-3 font-mono text-[11px] leading-relaxed text-foreground">
          {scope.conclusion}
        </p>
      </Section>

      <Section icon={Zap} title="Ёмкость каналов выгрузки">
        <div className="grid gap-3 md:grid-cols-2">
          {[capacity.blind, capacity.admin].map((ch) => (
            <div key={ch.title} className="rounded-md border border-border bg-secondary/40 p-3">
              <h4 className="font-mono text-[12px] text-foreground">{ch.title}</h4>
              <dl className="mt-2 space-y-1.5 font-mono text-[11px]">
                <div>
                  <dt className="text-muted-foreground">канал</dt>
                  <dd className="text-foreground">{ch.rate}</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">пропускная способность</dt>
                  <dd className="text-foreground">{ch.throughput}</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">если бы было 1 млн строк</dt>
                  <dd className="text-foreground">{ch.million}</dd>
                </div>
              </dl>
              <p className="mt-2 font-mono text-[11px] leading-relaxed text-muted-foreground">
                {ch.verdict}
              </p>
            </div>
          ))}
        </div>

        <p className="mt-3 font-mono text-[11px] leading-relaxed text-muted-foreground">
          {capacity.pagination}
        </p>

        <div className="mt-3">
          <h4 className="mb-1.5 font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
            Что осталось дозабрать по этому вектору
          </h4>
          <ul className="space-y-1 font-mono text-[12px] text-foreground">
            {capacity.remaining.map((item) => (
              <li key={item}>— {item}</li>
            ))}
          </ul>
        </div>
      </Section>
    </div>
  )
}
