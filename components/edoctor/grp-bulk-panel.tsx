import { Database, Gauge, KeyRound, Layers, Scale } from 'lucide-react'
import { bulk as doc } from '@/lib/grp'

function Section({
  title,
  icon: Icon,
  children,
}: {
  title: string
  icon: typeof Gauge
  children: React.ReactNode
}) {
  return (
    <section className="border-t border-border pt-4">
      <h3 className="mb-2 flex items-center gap-2 font-mono text-[10px] tracking-[0.18em] text-muted-foreground uppercase">
        <Icon className="h-3.5 w-3.5" aria-hidden />
        {title}
      </h3>
      {children}
    </section>
  )
}

function Table({
  head,
  rows,
}: {
  head: string[]
  rows: Array<Array<string | number>>
}) {
  return (
    <div className="mt-3 overflow-hidden rounded-md border border-border">
      <table className="w-full border-collapse font-mono text-[12px]">
        <thead>
          <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
            {head.map((cell) => (
              <th key={cell} scope="col" className="px-3 py-2 font-normal">
                {cell}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={String(row[0])} className="border-t border-border/70">
              {row.map((cell, index) => (
                <td
                  key={index}
                  className={`px-3 py-1.5 ${
                    index === 0
                      ? 'whitespace-nowrap text-foreground'
                      : 'text-muted-foreground'
                  } ${typeof cell === 'number' ? 'tabular-nums' : ''}`}
                >
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function GrpBulkPanel() {
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <header className="rounded-md border border-border bg-secondary/40 p-4">
        <h3 className="font-mono text-[13px] tracking-[0.1em] uppercase">{doc.title}</h3>
        <p className="mt-2 text-foreground/90">{doc.question}</p>
        <p className="mt-3 border-l-2 border-accent pl-3 text-foreground">{doc.verdict}</p>
      </header>

      <Section title="Каналы и их ёмкость" icon={Layers}>
        <Table
          head={['канал', 'сколько несёт', 'почему', 'пакетом']}
          rows={doc.channels.map((channel) => [
            channel.name,
            channel.carries,
            channel.why,
            channel.bulk ? 'да' : 'нет',
          ])}
        />
      </Section>

      <Section title={doc.cardProof.title} icon={Scale}>
        <p>{doc.cardProof.detail}</p>
        <Table
          head={['проба', 'байт', 'вывод']}
          rows={doc.cardProof.rows.map((row) => [row.case, row.bytes, row.verdict])}
        />
        <p className="mt-3 text-foreground/90">{doc.cardProof.conclusion}</p>
      </Section>

      <Section title={doc.arithmetic.title} icon={Gauge}>
        <Table
          head={['величина', 'значение']}
          rows={doc.arithmetic.rows.map((row) => [row.case, row.value])}
        />
        <p className="mt-3 text-foreground/90">{doc.arithmetic.conclusion}</p>
      </Section>

      <Section title={doc.credentialHunt.title} icon={KeyRound}>
        <p className="font-mono text-[11px] tracking-[0.08em] uppercase">Проверено</p>
        <ul className="mt-1.5 space-y-1 font-mono text-[12px]">
          {doc.credentialHunt.done.map((item) => (
            <li key={item} className="flex gap-2">
              <span aria-hidden className="text-muted-foreground/60">
                —
              </span>
              <span className="text-foreground/85">{item}</span>
            </li>
          ))}
        </ul>
        <p className="mt-4 font-mono text-[11px] tracking-[0.08em] uppercase">Осталось</p>
        <ol className="mt-1.5 space-y-1 font-mono text-[12px]">
          {doc.credentialHunt.next.map((item, index) => (
            <li key={item} className="flex gap-2">
              <span aria-hidden className="text-muted-foreground/60">
                {index + 1}.
              </span>
              <span className="text-foreground/85">{item}</span>
            </li>
          ))}
        </ol>
        <p className="mt-4 border-l-2 border-border pl-3 font-mono text-[12px] text-foreground/80">
          {doc.credentialHunt.tooling}
        </p>
      </Section>

      <Section title={doc.ifNoPassword.title} icon={Database}>
        <Table
          head={['мера', 'эффект', 'пояснение']}
          rows={doc.ifNoPassword.rows.map((row) => [row.case, row.gain, row.note])}
        />
      </Section>

      <p className="font-mono text-[11px] leading-relaxed text-muted-foreground">
        Данные измерений: {doc.generatedAt}. Источники — живые пробы к
        grp.nalog.gov.by (findPerson, режимы 10 и 12) и слепый канал инъекции в
        параметр УНП.
      </p>
    </div>
  )
}
