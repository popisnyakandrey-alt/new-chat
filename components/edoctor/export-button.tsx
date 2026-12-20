'use client'

import { Download } from 'lucide-react'
import { schema, sampleRows, target } from '@/lib/edoctor'
import adminPanel from '@/data/edoctor/admin_panel.json'

export function ExportButton() {
  const download = () => {
    const payload = {
      target: {
        host: target.host,
        finding: target.finding,
        severity: target.severity,
        database: target.database,
        capturedAt: target.capturedAt,
      },
      schema,
      rows: sampleRows,
      adminPanel,
    }
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `f13-${target.host.replace(/\./g, '_')}-dump.json`
    link.click()
    URL.revokeObjectURL(url)
  }

  return (
    <button
      type="button"
      onClick={download}
      aria-label="Скачать дамп базы в JSON"
      className="flex items-center gap-1.5 rounded-md border border-border px-2.5 py-1.5 font-mono text-[11px] text-muted-foreground transition-colors hover:border-ok/50 hover:text-foreground"
    >
      <Download className="h-3.5 w-3.5" aria-hidden />
      JSON
    </button>
  )
}
