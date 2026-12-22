'use client'

import { useMemo, useState } from 'react'
import { Database, FileWarning, Table2, Rows3, Waypoints, Users, KeyRound, Shield, Activity } from 'lucide-react'
import { target, schema, sampleRows, tablesWithRows, tablesWithSamples } from '@/lib/edoctor'
import { finding as grpFinding, pgRest } from '@/lib/grp'
import { TableIndex } from './table-index'
import { SchemaPanel } from './schema-panel'
import { RowsPanel } from './rows-panel'
import { PeoplePanel } from './people-panel'
import { FindingPanel } from './finding-panel'
import { MethodPanel } from './method-panel'
import { AccessPanel } from './access-panel'
import { AdminPanelView } from './admin-panel'
import { OracleStrip } from './oracle-strip'
import { ExportButton } from './export-button'
import { StatusPanel } from './status-panel'
import { GrpView } from './grp-view'
import { GrpRestView } from './grp-rest-view'

type Tab = 'finding' | 'status' | 'access' | 'admin' | 'people' | 'schema' | 'rows' | 'method'
type Scope = 'edoctor' | 'grp' | 'pgrest'

const TABS: Array<{ id: Tab; label: string; icon: typeof Database }> = [
  { id: 'finding', label: 'Находка', icon: FileWarning },
  { id: 'status', label: 'Статус', icon: Activity },
  { id: 'access', label: 'Доступ', icon: KeyRound },
  { id: 'admin', label: 'Админка', icon: Shield },
  { id: 'people', label: 'Люди', icon: Users },
  { id: 'schema', label: 'Схема', icon: Table2 },
  { id: 'rows', label: 'Строки', icon: Rows3 },
  { id: 'method', label: 'Метод', icon: Waypoints },
]

const SCOPES: Array<{ id: Scope; label: string }> = [
  { id: 'edoctor', label: 'F-13 · bsl.by' },
  { id: 'grp', label: 'F-14 · grp.nalog.gov.by' },
  { id: 'pgrest', label: 'F-18 · grp REST' },
]

export function DumpViewer() {
  const [scope, setScope] = useState<Scope>('edoctor')
  const [tab, setTab] = useState<Tab>('finding')
  const [table, setTable] = useState<string>(() => {
    const sampled = tablesWithSamples()
    if (sampled.length) return sampled[0]
    const populated = tablesWithRows()
    return populated[0] ?? Object.keys(schema)[0] ?? ''
  })

  const stats = useMemo(() => {
    const tables = Object.keys(schema)
    const withRows = tablesWithRows()
    const totalRows = withRows.reduce((sum, t) => sum + (schema[t]?.rows ?? 0), 0)
    const columns = tables.reduce((sum, t) => sum + (schema[t]?.columns.length ?? 0), 0)
    const sampled = Object.keys(sampleRows).filter(
      (t) => Object.keys(sampleRows[t] ?? {}).length > 0
    ).length
    return { tables: tables.length, withRows: withRows.length, totalRows, columns, sampled }
  }, [])

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <header className="sticky top-0 z-20 border-b border-border bg-background/95 backdrop-blur">
        <div className="mx-auto flex max-w-[110rem] flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-2.5">
            <span className="rounded-sm bg-critical px-1.5 py-0.5 font-mono text-[10px] font-semibold tracking-[0.1em] text-background">
              {scope === 'edoctor'
                ? target.severity
                : scope === 'grp'
                  ? grpFinding.severity
                  : pgRest.severity}
            </span>
            <div role="tablist" aria-label="Находки отчёта" className="flex items-center gap-1">
              {SCOPES.map((item) => (
                <button
                  key={item.id}
                  role="tab"
                  type="button"
                  aria-selected={scope === item.id}
                  onClick={() => setScope(item.id)}
                  className={`rounded-md px-2 py-1 font-mono text-[12px] transition-colors ${
                    scope === item.id
                      ? 'bg-accent text-foreground'
                      : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          <dl className="flex flex-wrap items-center gap-x-5 gap-y-1 font-mono text-[11px] text-muted-foreground">
            {scope === 'edoctor' ? (
              <>
                <div className="flex gap-1.5">
                  <dt>finding</dt>
                  <dd className="text-foreground">{target.finding}</dd>
                </div>
                <div className="flex gap-1.5">
                  <dt>вектор</dt>
                  <dd className="text-foreground">
                    {target.handler} → {target.parameter}
                  </dd>
                </div>
                <div className="flex gap-1.5">
                  <dt>база</dt>
                  <dd className="text-foreground">{target.database}</dd>
                </div>
                <div className="flex gap-1.5">
                  <dt>съём</dt>
                  <dd className="text-foreground">{target.capturedAt}</dd>
                </div>
              </>
            ) : scope === 'grp' ? (
              <>
                <div className="flex gap-1.5">
                  <dt>finding</dt>
                  <dd className="text-foreground">{grpFinding.id}</dd>
                </div>
                <div className="flex gap-1.5">
                  <dt>вектор</dt>
                  <dd className="text-foreground">
                    SearchDataAction → УНП
                  </dd>
                </div>
                <div className="flex gap-1.5">
                  <dt>база</dt>
                  <dd className="text-foreground">
                    {grpFinding.database.engine} · {grpFinding.database.schemaTables} таблиц
                  </dd>
                </div>
                <div className="flex gap-1.5">
                  <dt>съём</dt>
                  <dd className="text-foreground">{grpFinding.capturedAt}</dd>
                </div>
              </>
            ) : (
              <>
                <div className="flex gap-1.5">
                  <dt>finding</dt>
                  <dd className="text-foreground">{pgRest.id}</dd>
                </div>
                <div className="flex gap-1.5">
                  <dt>вектор</dt>
                  <dd className="text-foreground">REST · поле operation</dd>
                </div>
                <div className="flex gap-1.5">
                  <dt>база</dt>
                  <dd className="text-foreground">
                    {pgRest.database.engine} · {pgRest.database.name}
                  </dd>
                </div>
                <div className="flex gap-1.5">
                  <dt>съём</dt>
                  <dd className="text-foreground">{pgRest.capturedAt}</dd>
                </div>
              </>
            )}
          </dl>

          <div className="ml-auto flex items-center gap-3">
            {scope === 'edoctor' && (
              <>
                <ExportButton />
                <div className="hidden w-72 xl:block">
                  <OracleStrip />
                </div>
              </>
            )}
          </div>
        </div>
      </header>

      {scope === 'grp' ? (
        <main className="mx-auto w-full max-w-[110rem] flex-1 px-4 py-5 sm:px-6">
          <GrpView />
        </main>
      ) : scope === 'pgrest' ? (
        <main className="mx-auto w-full max-w-[110rem] flex-1 px-4 py-5 sm:px-6">
          <GrpRestView />
        </main>
      ) : (
        <div className="mx-auto grid w-full max-w-[110rem] flex-1 grid-cols-1 gap-0 px-0 lg:grid-cols-[17rem_1fr]">
        <aside className="border-b border-border lg:border-r lg:border-b-0">
          <div className="flex max-h-[38vh] flex-col overflow-hidden lg:sticky lg:top-[4.25rem] lg:max-h-none lg:h-[calc(100vh-4.25rem)]">
            <TableIndex selected={table} onSelect={setTable} />
          </div>
        </aside>

        <main className="min-w-0 px-4 py-5 sm:px-6">
          <div className="mb-5 flex flex-wrap items-center gap-x-6 gap-y-2 border-b border-border pb-3 font-mono text-[11px] text-muted-foreground">
            <span>
              таблиц: <span className="text-foreground">{stats.tables}</span>
            </span>
            <span>
              непустых: <span className="text-foreground">{stats.withRows}</span>
            </span>
            <span>
              строк всего: <span className="text-foreground">{stats.totalRows}</span>
            </span>
            <span>
              колонок: <span className="text-foreground">{stats.columns}</span>
            </span>
            <span>
              с выборкой: <span className="text-foreground">{stats.sampled}</span>
            </span>
          </div>

          <div role="tablist" aria-label="Разделы дампа" className="mb-5 flex gap-1">
            {TABS.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                role="tab"
                type="button"
                aria-selected={tab === id}
                onClick={() => setTab(id)}
                className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 font-mono text-[12px] transition-colors ${
                  tab === id
                    ? 'bg-accent text-foreground'
                    : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'
                }`}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden />
                {label}
              </button>
            ))}
          </div>

          {tab === 'finding' && (
            <div className="space-y-4">
              <div className="xl:hidden">
                <OracleStrip />
              </div>
              <FindingPanel />
            </div>
          )}

          {tab === 'status' && <StatusPanel />}

          {tab === 'access' && <AccessPanel />}

          {tab === 'admin' && <AdminPanelView />}

          {tab === 'people' && <PeoplePanel />}

          {tab === 'schema' && <SchemaPanel table={table} />}

          {tab === 'rows' && <RowsPanel table={table} />}

          {tab === 'method' && <MethodPanel />}
        </main>
      </div>
      )}
    </div>
  )
}
