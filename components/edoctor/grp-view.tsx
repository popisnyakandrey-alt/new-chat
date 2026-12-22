'use client'

import { useState } from 'react'
import {
  FileWarning,
  Gauge,
  GitCompareArrows,
  ListChecks,
  ScrollText,
  Table2,
  Radar,
  Search,
  Users,
  Waypoints,
  Database,
  IdCard,
  Layers,
  ShieldAlert,
} from 'lucide-react'
import { finding } from '@/lib/grp'
import { GrpDataPanel } from './grp-data-panel'
import { GrpPersonPanel } from './person-panel'
import { GrpBulkPanel } from './grp-bulk-panel'
import {
  GrpAppSearchPanel,
  GrpBodiesPanel,
  GrpContourPanel,
  GrpFindingPanel,
  GrpMatrixPanel,
  GrpMethodPanel,
  GrpOraclePanel,
  GrpPeoplePanel,
  GrpSchemaPanel,
  GrpSpeedPanel,
  GrpTablesPanel,
} from './grp-panels'
import { GrpChainPanel } from './grp-chain-panel'

type Tab =
  | 'finding'
  | 'oracle'
  | 'matrix'
  | 'bodies'
  | 'schema'
  | 'data'
  | 'person'
  | 'contour'
  | 'people'
  | 'bulk'
  | 'speed'
  | 'app'
  | 'tables'
  | 'chain'
  | 'method'

const TABS: Array<{ id: Tab; label: string; icon: typeof Table2 }> = [
  { id: 'finding', label: 'Находка', icon: FileWarning },
  { id: 'oracle', label: 'Оракул', icon: GitCompareArrows },
  { id: 'matrix', label: 'Матрица', icon: ListChecks },
  { id: 'bodies', label: 'Ответы', icon: ScrollText },
  { id: 'schema', label: 'Схема', icon: Table2 },
  { id: 'data', label: 'Данные', icon: Database },
  { id: 'person', label: 'Карточка', icon: IdCard },
  { id: 'contour', label: 'Контур', icon: Radar },
  { id: 'people', label: 'Выгрузка', icon: Users },
  { id: 'bulk', label: 'Массово', icon: Layers },
  { id: 'speed', label: 'Темп', icon: Gauge },
  { id: 'app', label: 'Приложение', icon: Search },
  { id: 'tables', label: 'Таблицы', icon: ListChecks },
  { id: 'chain', label: 'Цепочка', icon: ShieldAlert },
  { id: 'method', label: 'Метод', icon: Waypoints },
]

export function GrpView() {
  const [tab, setTab] = useState<Tab>('finding')

  return (
    <div className="min-w-0">
      <div
        role="tablist"
        aria-label="Разделы находки F-14"
        className="mb-5 flex flex-wrap gap-1"
      >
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

      {tab === 'finding' && <GrpFindingPanel />}
      {tab === 'oracle' && <GrpOraclePanel />}
      {tab === 'matrix' && <GrpMatrixPanel />}
      {tab === 'bodies' && <GrpBodiesPanel />}
      {tab === 'schema' && <GrpSchemaPanel />}
      {tab === 'data' && <GrpDataPanel />}
      {tab === 'person' && <GrpPersonPanel />}
      {tab === 'contour' && <GrpContourPanel />}
      {tab === 'people' && <GrpPeoplePanel />}
      {tab === 'bulk' && <GrpBulkPanel />}
      {tab === 'speed' && <GrpSpeedPanel />}
      {tab === 'app' && <GrpAppSearchPanel />}
      {tab === 'tables' && <GrpTablesPanel />}
      {tab === 'chain' && <GrpChainPanel />}
      {tab === 'method' && <GrpMethodPanel />}

      <p className="mt-6 border-t border-border pt-3 font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
        {finding.id} · {finding.host} · {finding.capturedAt}
      </p>
    </div>
  )
}
