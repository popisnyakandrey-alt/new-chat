'use client'

import { useState } from 'react'
import {
  FileWarning,
  GitCompareArrows,
  Database,
  ScrollText,
  ShieldAlert,
  Waypoints,
} from 'lucide-react'
import { pgRest } from '@/lib/grp'
import {
  GrpRestDatabasePanel,
  GrpRestDataPanel,
  GrpRestFindingPanel,
  GrpRestLimitsPanel,
  GrpRestMethodPanel,
  GrpRestOraclePanel,
} from './grp-rest-panels'

type Tab = 'finding' | 'oracle' | 'database' | 'data' | 'limits' | 'method'

const TABS: Array<{ id: Tab; label: string; icon: typeof Database }> = [
  { id: 'finding', label: 'Находка', icon: FileWarning },
  { id: 'oracle', label: 'Оракул', icon: GitCompareArrows },
  { id: 'database', label: 'База', icon: Database },
  { id: 'data', label: 'Данные', icon: ScrollText },
  { id: 'limits', label: 'Границы', icon: ShieldAlert },
  { id: 'method', label: 'Метод', icon: Waypoints },
]

export function GrpRestView() {
  const [tab, setTab] = useState<Tab>('finding')

  return (
    <div className="min-w-0">
      <div role="tablist" aria-label="Разделы находки F-18" className="mb-5 flex flex-wrap gap-1">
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

      {tab === 'finding' && <GrpRestFindingPanel />}
      {tab === 'oracle' && <GrpRestOraclePanel />}
      {tab === 'database' && <GrpRestDatabasePanel />}
      {tab === 'data' && <GrpRestDataPanel />}
      {tab === 'limits' && <GrpRestLimitsPanel />}
      {tab === 'method' && <GrpRestMethodPanel />}

      <p className="mt-6 border-t border-border pt-3 font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
        {pgRest.id} · {pgRest.host} · {pgRest.capturedAt}
      </p>
    </div>
  )
}
