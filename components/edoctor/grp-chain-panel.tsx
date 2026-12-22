'use client'

import { chain } from '@/lib/grp'

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="border-t border-border pt-4">
      <h3 className="mb-2 font-mono text-[10px] tracking-[0.18em] text-muted-foreground uppercase">
        {title}
      </h3>
      {children}
    </section>
  )
}

function State({ granted }: { granted: boolean }) {
  return (
    <span className={granted ? 'text-ok' : 'text-muted-foreground'}>
      {granted ? 'да' : 'нет'}
    </span>
  )
}

function Verdict({ state }: { state: string }) {
  const tone =
    state === 'открыто' ? 'text-critical' : state === 'закрыто' ? 'text-ok' : 'text-warn'
  return <span className={tone}>{state}</span>
}

function Table({
  head,
  children,
}: {
  head: string[]
  children: React.ReactNode
}) {
  return (
    <div className="mt-3 overflow-hidden rounded-md border border-border">
      <table className="w-full border-collapse font-mono text-[12px]">
        <thead>
          <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
            {head.map((title) => (
              <th key={title} scope="col" className="px-3 py-2 font-normal">
                {title}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  )
}

export function GrpChainPanel() {
  const doc = chain
  const exportRows: Array<[string, React.ReactNode]> = [
    ['таблица журнала', doc.export.logTable ?? '—'],
    ['строк в журнале', doc.export.rowsCount ?? '—'],
    ['файл дампа', doc.export.fileName],
    ['каталог на хосте', doc.export.directoryPath ?? '—'],
    ['объект DIRECTORY', doc.export.directoryName ?? '—'],
  ]

  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <div className="rounded-md border border-border bg-secondary/40 p-4">
        <p className="text-foreground">{doc.summary}</p>
      </div>

      <Section title="Права сессии">
        <Table head={['привилегия', 'выдана', 'что даёт']}>
          {doc.privileges.map((row) => (
            <tr key={row.name} className="border-t border-border/70 align-top">
              <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{row.name}</td>
              <td className="px-3 py-1.5">
                <State granted={row.granted} />
              </td>
              <td className="px-3 py-1.5 text-muted-foreground">{row.note}</td>
            </tr>
          ))}
        </Table>
      </Section>

      <Section title="Роли">
        <Table head={['роль', 'выдана', 'включена в сессии', 'комментарий']}>
          {doc.roles.map((row) => (
            <tr key={row.name} className="border-t border-border/70 align-top">
              <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{row.name}</td>
              <td className="px-3 py-1.5">
                <State granted={row.granted} />
              </td>
              <td className="px-3 py-1.5">
                <State granted={row.enabled} />
              </td>
              <td className="px-3 py-1.5 text-muted-foreground">{row.note}</td>
            </tr>
          ))}
        </Table>
      </Section>

      <Section title="Словарь экземпляра">
        <Table head={['объект', 'читается', 'комментарий']}>
          {doc.dictionary.map((row) => (
            <tr key={row.name} className="border-t border-border/70 align-top">
              <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{row.name}</td>
              <td className="px-3 py-1.5">
                <State granted={row.readable} />
              </td>
              <td className="px-3 py-1.5 text-muted-foreground">{row.note}</td>
            </tr>
          ))}
        </Table>
      </Section>

      <Section title="Эскалация">
        <Table head={['вектор', 'состояние', 'деталь']}>
          {doc.escalation.map((row) => (
            <tr key={row.vector} className="border-t border-border/70 align-top">
              <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{row.vector}</td>
              <td className="px-3 py-1.5">
                <Verdict state={row.state} />
              </td>
              <td className="px-3 py-1.5 text-muted-foreground">{row.detail}</td>
            </tr>
          ))}
        </Table>
      </Section>

      <Section title="Выгрузка МНС">
        <p>{doc.export.note}</p>
        <dl className="mt-3 grid gap-x-4 gap-y-1 font-mono text-[12px] sm:grid-cols-[11rem_1fr]">
          {exportRows.map(([term, value]) => (
            <div key={term} className="contents">
              <dt className="text-muted-foreground">{term}</dt>
              <dd className="break-words text-foreground">{value}</dd>
            </div>
          ))}
        </dl>
      </Section>

      <Section title="Подключение к базе (JDBC)">
        <p>{doc.jdbc.passwordNote}</p>
        <dl className="mt-3 grid gap-x-4 gap-y-1 font-mono text-[12px] sm:grid-cols-[11rem_1fr]">
          <div className="contents">
            <dt className="text-muted-foreground">таблиц с JDBC</dt>
            <dd className="break-words text-foreground">{doc.jdbc.tablesCount ?? '—'}</dd>
          </div>
          <div className="contents">
            <dt className="text-muted-foreground">схема исходников</dt>
            <dd className="break-words text-foreground">{doc.jdbc.sourceOwner ?? '—'}</dd>
          </div>
          <div className="contents">
            <dt className="text-muted-foreground">строк с маркером</dt>
            <dd className="break-words text-foreground">{doc.jdbc.sourceMarkerLines ?? '—'}</dd>
          </div>
          <div className="contents">
            <dt className="text-muted-foreground">литерал пароля</dt>
            <dd className="break-words text-foreground">{doc.jdbc.passwordLiterals}</dd>
          </div>
        </dl>
        <p className="mt-2 text-[12px]">{doc.jdbc.tableNote}</p>
        <p className="mt-1 text-[12px] text-muted-foreground">{doc.jdbc.sourceMarkerNote}</p>
        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          <div className="rounded-md border border-border bg-secondary/40 p-3">
            <div className="font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              есть в исходниках
            </div>
            <div className="mt-1 font-mono text-[12px] text-foreground">
              {doc.jdbc.tokensFound.join(' · ')}
            </div>
          </div>
          <div className="rounded-md border border-border bg-secondary/40 p-3">
            <div className="font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              не найдено
            </div>
            <div className="mt-1 font-mono text-[12px] text-foreground">
              {doc.jdbc.tokensAbsent.join(' · ')}
            </div>
          </div>
        </div>
        {doc.jdbc.sourceLines.length > 0 && (
          <div className="mt-3 space-y-2">
            {doc.jdbc.sourceLines.map((line) => (
              <div key={line.line}>
                <div className="font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                  строка {line.line}
                  {line.owner ? ` · ${line.owner}.${line.name}` : ''} · {line.length} симв.
                </div>
                <pre className="mt-1 overflow-x-auto rounded-md border border-border bg-secondary/40 p-3 font-mono text-[12px] text-foreground">
                  {line.text}
                </pre>
              </div>
            ))}
          </div>
        )}
      </Section>

      <p className="border-t border-border pt-4 text-foreground">{doc.verdict}</p>
    </div>
  )
}
