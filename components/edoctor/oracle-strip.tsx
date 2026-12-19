import { target } from '@/lib/edoctor'

/**
 * The blind oracle in one picture: the same request returns the full news
 * block when the injected condition holds and a 9-byte stub when it does not.
 * Everything else in this dump is read through that length difference.
 */
export function OracleStrip() {
  const max = target.oracleTrue
  const trueWidth = 100
  const falseWidth = Math.max((target.oracleFalse / max) * trueWidth, 1.2)

  return (
    <div className="rounded-md border border-border bg-card/60 p-3">
      <div className="mb-2 flex items-baseline justify-between">
        <span className="font-mono text-[10px] tracking-[0.18em] text-muted-foreground uppercase">
          Оракул ответа
        </span>
        <span className="font-mono text-[10px] text-muted-foreground">
          длина тела ответа
        </span>
      </div>

      <div className="flex flex-col gap-1.5">
        <div className="flex items-center gap-2">
          <span className="w-12 shrink-0 font-mono text-[11px] text-ok">TRUE</span>
          <div className="h-2.5 flex-1 overflow-hidden rounded-sm bg-secondary">
            <div
              className="h-full rounded-sm bg-ok"
              style={{ width: `${trueWidth}%` }}
            />
          </div>
          <span className="w-16 shrink-0 text-right font-mono text-[11px] text-foreground">
            {target.oracleTrue} B
          </span>
        </div>

        <div className="flex items-center gap-2">
          <span className="w-12 shrink-0 font-mono text-[11px] text-critical">FALSE</span>
          <div className="h-2.5 flex-1 overflow-hidden rounded-sm bg-secondary">
            <div
              className="h-full rounded-sm bg-critical"
              style={{ width: `${falseWidth}%` }}
            />
          </div>
          <span className="w-16 shrink-0 text-right font-mono text-[11px] text-foreground">
            {target.oracleFalse} B
          </span>
        </div>
      </div>

      <p className="mt-2.5 font-mono text-[11px] leading-relaxed text-muted-foreground">
        <span className="text-foreground">&lt;h5&gt;&lt;/h5&gt;</span> при ложном условии — HTML
        новости при истинном. По этой разнице читается любой байт БД.
      </p>
    </div>
  )
}
