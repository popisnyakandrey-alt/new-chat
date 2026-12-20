'use client'

import { useState, type ReactNode } from 'react'
import {
  AlertTriangle,
  ArrowRight,
  Cookie,
  Fingerprint,
  KeyRound,
  ShieldAlert,
  Users,
} from 'lucide-react'
import accessRaw from '@/data/edoctor/access.json'

type Row = Record<string, string | number | null>

type AccountGroup = {
  table: string
  label: string
  total: number
  storage: string
  storageNote: string
  loginPage?: string
  postTo?: string
  fields?: string[]
  groups?: Array<{ id: string; name: string }>
  md5Rows?: number
  passwordEqualsLogin?: number
  rows: Row[]
}

type VerificationStep = {
  name: string
  request: string
  response: string
  result: string
  evidence: string
  note?: string
}

type AccessDump = {
  generatedAt: string
  source: {
    host: string
    endpoint: string
    handler: string
    parameter: string
    database: string
    authRequired: boolean
    summary: string
    steps: string[]
  }
  accounts: AccountGroup[]
  session: { cookie: string; format: string; note: string }
  verification: { capturedAt: string; tool: string; steps: VerificationStep[] }
}

const access = accessRaw as AccessDump

function Secret({ value }: { value: string | null | undefined }) {
  const [open, setOpen] = useState(false)
  if (!value) return <span className="text-muted-foreground/50">null</span>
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

function Section({
  icon: Icon,
  title,
  lead,
  children,
}: {
  icon: typeof Users
  title: string
  lead: string
  children: ReactNode
}) {
  return (
    <section className="rounded-md border border-border bg-card">
      <div className="border-b border-border px-4 py-3">
        <h3 className="flex items-center gap-2 font-mono text-[12px] tracking-[0.12em] text-foreground uppercase">
          <Icon className="h-3.5 w-3.5 text-primary" aria-hidden />
          {title}
        </h3>
        <p className="mt-1.5 text-[13px] leading-relaxed text-muted-foreground">{lead}</p>
      </div>
      <div className="space-y-3 px-4 py-3.5">{children}</div>
    </section>
  )
}

function Chip({ children, tone = 'muted' }: { children: ReactNode; tone?: 'muted' | 'critical' | 'ok' | 'warn' }) {
  const tones = {
    muted: 'border-border text-muted-foreground',
    critical: 'border-critical/40 text-critical',
    ok: 'border-ok/40 text-ok',
    warn: 'border-warn/40 text-warn',
  }
  return (
    <span
      className={`inline-flex items-center rounded-sm border px-1.5 py-0.5 font-mono text-[10px] tracking-[0.08em] uppercase ${tones[tone]}`}
    >
      {children}
    </span>
  )
}

function AccountBlock({ group }: { group: AccountGroup }) {
  return (
    <article className="rounded-md border border-border bg-background/60 p-3.5">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <h4 className="font-mono text-[13px] text-foreground">{group.label}</h4>
        <div className="flex items-center gap-1.5">
          <Chip>{group.table}</Chip>
          <Chip tone="warn">{group.storage}</Chip>
          <Chip tone="muted">строк: {group.total}</Chip>
        </div>
      </div>

      <p className="mt-1.5 text-[13px] leading-relaxed text-muted-foreground">
        {group.storageNote}
      </p>

      {(group.loginPage || group.md5Rows !== undefined) && (
        <dl className="mt-2.5 grid gap-x-6 gap-y-1.5 font-mono text-[11px] sm:grid-cols-2">
          {group.loginPage && (
            <div>
              <dt className="text-muted-foreground">страница входа</dt>
              <dd className="text-foreground">GET {group.loginPage}</dd>
            </div>
          )}
          {group.postTo && (
            <div>
              <dt className="text-muted-foreground">обработчик</dt>
              <dd className="text-foreground">
                POST {group.postTo} · {(group.fields ?? []).join(', ')}
              </dd>
            </div>
          )}
          {group.md5Rows !== undefined && (
            <>
              <div>
                <dt className="text-muted-foreground">строк с md5-хешем</dt>
                <dd className="text-foreground">{group.md5Rows}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">пароль совпадает с логином</dt>
                <dd className="text-foreground">{group.passwordEqualsLogin}</dd>
              </div>
            </>
          )}
        </dl>
      )}

      {group.groups && group.groups.length > 0 && (
        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {group.groups.map((g) => (
            <Chip key={g.id} tone="muted">
              {g.name}
            </Chip>
          ))}
        </div>
      )}

      {group.rows.length > 0 && (
        <div className="mt-3 overflow-x-auto rounded-sm border border-border">
          <table className="w-full border-collapse font-mono text-[11px]">
            <tbody>
              {group.rows.map((row, i) => (
                <tr key={i} className="border-b border-border/60 last:border-0">
                  <td className="px-2 py-1 whitespace-nowrap text-muted-foreground">{row.id}</td>
                  <td className="px-2 py-1 whitespace-nowrap text-foreground">{row.login ?? row.name ?? row.uid ?? '—'}</td>
                  {row.fio !== undefined && (
                    <td className="px-2 py-1 whitespace-nowrap text-foreground">{row.fio ?? '—'}</td>
                  )}
                  {row.email !== undefined && (
                    <td className="px-2 py-1 whitespace-nowrap text-muted-foreground">{row.email ?? '—'}</td>
                  )}
                  {row.group !== undefined && (
                    <td className="px-2 py-1 whitespace-nowrap text-muted-foreground">{row.group}</td>
                  )}
                  {row.password !== undefined && (
                    <td className="px-2 py-1 whitespace-nowrap">
                      <Secret value={row.password as string} />
                    </td>
                  )}
                  {row.ip !== undefined && (
                    <td className="px-2 py-1 whitespace-nowrap text-muted-foreground">{row.ip}</td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </article>
  )
}

export function AccessPanel() {
  const src = access.source
  const beUsers = access.accounts.find((a) => a.table === 'ks_be_users')
  const feUsers = access.accounts.find((a) => a.table === 'ks_fe_users')
  const clients = access.accounts.find((a) => a.table === 'ks_client')
  const sessions = access.accounts.find((a) => a.table === 'ks_be_sessions')

  return (
    <div className="max-w-4xl space-y-4">
      <Section
        icon={ArrowRight}
        title="Откуда эти данные"
        lead="Никакого доступа к серверам: всё прочитано через один SQL-параметр публичной страницы новостей — анонимным запросом, без авторизации."
      >
        <dl className="grid gap-x-6 gap-y-2 font-mono text-[11px] sm:grid-cols-2">
          <div>
            <dt className="text-muted-foreground">хост</dt>
            <dd className="text-foreground">{src.host}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">обработчик</dt>
            <dd className="text-foreground">
              {src.endpoint} → {src.handler} → {src.parameter}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">база</dt>
            <dd className="text-foreground">{src.database}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">авторизация</dt>
            <dd className="text-critical">не требуется</dd>
          </div>
        </dl>
        <p className="text-[13px] leading-relaxed text-muted-foreground">{src.summary}</p>
        <ol className="space-y-1.5 font-mono text-[11px]">
          {src.steps.map((step, i) => (
            <li key={i} className="flex gap-2 text-muted-foreground">
              <span className="text-primary">→</span>
              <span>{step}</span>
            </li>
          ))}
        </ol>
      </Section>

      <Section
        icon={Users}
        title="Что это за аккаунты"
        lead="В базе четыре разных среза: администраторы сайта, пользователи портала, клиники-организации и журнал входов администраторов."
      >
        {beUsers && <AccountBlock group={beUsers} />}
        {feUsers && <AccountBlock group={feUsers} />}
        {clients && <AccountBlock group={clients} />}
        {sessions && <AccountBlock group={sessions} />}
      </Section>

      <Section
        icon={KeyRound}
        title="Как в них авторизоваться"
        lead="Две независимые формы входа. Обе проверены на живом сайте извлечёнными учётными данными."
      >
        {access.verification.steps.map((step) => (
          <article key={step.name} className="rounded-md border border-border bg-background/60 p-3.5">
            <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
              <h4 className="font-mono text-[13px] text-foreground">{step.name}</h4>
              <Chip tone="ok">{step.result}</Chip>
            </div>
            <dl className="mt-2.5 space-y-2 font-mono text-[11px]">
              <div>
                <dt className="text-muted-foreground">запрос</dt>
                <dd className="mt-0.5 rounded-sm border border-border bg-secondary/50 px-2 py-1.5 break-all text-foreground">
                  {step.request}
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground">ответ</dt>
                <dd className="mt-0.5 rounded-sm border border-border bg-secondary/50 px-2 py-1.5 break-all text-foreground">
                  {step.response}
                </dd>
              </div>
            </dl>
            <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground">{step.evidence}</p>
            {step.note && (
              <p className="mt-1 text-[12px] leading-relaxed text-muted-foreground/80">{step.note}</p>
            )}
          </article>
        ))}

        <article className="rounded-md border border-critical/30 bg-critical/5 p-3.5">
          <h4 className="flex items-center gap-2 font-mono text-[12px] tracking-[0.1em] text-critical uppercase">
            <Cookie className="h-3.5 w-3.5" aria-hidden />
            сессионная cookie {access.session.cookie}
          </h4>
          <pre className="mt-2 overflow-x-auto rounded-sm border border-border bg-secondary/50 px-2 py-1.5 font-mono text-[11px] whitespace-pre-wrap break-all text-foreground">
            {access.session.format}
          </pre>
          <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground">
            {access.session.note}
          </p>
        </article>

        <ul className="space-y-1.5">
          {[
            'Пароли администраторов лежат в базе открытым текстом — восстановление не требуется.',
            'Пароли пользователей — md5 без соли: подбор по словарю и радужным таблицам занимает секунды.',
            'Cookie с сессией переносима: скопированный feuser = готовая авторизация под жертвой.',
            'md5-хеш пароля уезжает в cookie, а значит попадает в логи, кэш и перехват трафика.',
            'Админка ведёт историю входов: в ks_be_sessions видны sid, uid, IP и время каждого захода.',
          ].map((risk) => (
            <li key={risk} className="flex gap-2 text-[13px] leading-relaxed text-muted-foreground">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warn" aria-hidden />
              <span>{risk}</span>
            </li>
          ))}
        </ul>

        <p className="flex items-start gap-2 font-mono text-[11px] text-muted-foreground/80">
          <Fingerprint className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
          <span>
            проверка выполнена {access.verification.capturedAt} скриптом {access.verification.tool}
          </span>
        </p>
      </Section>

      <p className="flex items-start gap-2 rounded-md border border-border bg-card px-3.5 py-3 text-[12px] leading-relaxed text-muted-foreground">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-critical" aria-hidden />
        <span>
          Полный доступ администратора получен из дампа базы без единого запроса к сайту: учётные
          данные уже находились в извлечённых таблицах. Авторизация на сайте — только проверка, что
          найденные пароли действительно принимаются.
        </span>
      </p>
    </div>
  )
}
