import { pgRest } from '@/lib/grp'

function Section({
  title,
  children,
}: {
  title: string
  children: React.ReactNode
}) {
  return (
    <section className="border-t border-border pt-4">
      <h3 className="mb-2 font-mono text-[10px] tracking-[0.18em] text-muted-foreground uppercase">
        {title}
      </h3>
      {children}
    </section>
  )
}

function Defs({ rows }: { rows: Array<[string, React.ReactNode]> }) {
  return (
    <dl className="grid gap-x-4 gap-y-1 font-mono text-[12px] sm:grid-cols-[12rem_1fr]">
      {rows.map(([term, value]) => (
        <div key={term} className="contents">
          <dt className="text-muted-foreground">{term}</dt>
          <dd className="break-words text-foreground">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

export function GrpRestFindingPanel() {
  const f = pgRest
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <div className="rounded-md border border-critical/40 bg-critical-dim/30 p-4">
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span className="rounded-sm bg-critical px-2 py-0.5 font-mono text-[11px] font-medium text-background">
            {f.severity}
          </span>
          <span className="font-mono text-[12px] text-foreground">
            {f.id} — неаутентифицированная blind SQLi в REST-эндпоинте проверки лица
          </span>
        </div>
        <p>{f.summary}</p>
      </div>

      <Section title="Вектор">
        <Defs
          rows={[
            ['Хост', f.host],
            ['Эндпоинт', f.endpoint],
            ['Контур', f.service],
            ['Аутентификация', 'не требуется'],
            ['Съём', f.capturedAt],
          ]}
        />
        <div className="mt-3">
          <p className="mb-1 font-mono text-[11px] text-muted-foreground">Тело запроса</p>
          <pre className="overflow-x-auto rounded-md border border-border bg-secondary/50 p-3 font-mono text-[11px] leading-relaxed whitespace-pre-wrap text-ok/85">
            {f.request.body}
          </pre>
        </div>
        <p className="mt-3">{f.request.note}</p>
      </Section>

      <Section title="Поля запроса">
        <ul className="divide-y divide-border/60">
          {f.request.fields.map(([name, role]) => (
            <li key={name} className="flex flex-wrap gap-x-3 py-1.5">
              <span className="font-mono text-[12px] text-foreground">{name}</span>
              <span className="font-mono text-[11px] text-muted-foreground">{role}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Последствия">
        <ul className="list-disc space-y-1 pl-4">
          {f.impact.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>

      <Section title="Исправление">
        <ul className="list-disc space-y-1 pl-4">
          {f.fix.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>
    </div>
  )
}

export function GrpRestOraclePanel() {
  const o = pgRest.oracle
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Оракул">
        <Defs
          rows={[
            ['Истинное условие', `${o.trueRows} строк в ответе`],
            ['Ложное условие', `${o.falseRows} строк в ответе`],
          ]}
        />
        <p className="mt-2">{o.note}</p>
      </Section>

      <Section title="Каналы">
        <ul className="divide-y divide-border/60">
          {o.channels.map((channel) => (
            <li key={channel.name} className="py-2">
              <div className="flex flex-wrap items-baseline gap-x-3">
                <span className="font-mono text-[12px] text-foreground">{channel.name}</span>
                <span className="font-mono text-[11px] text-accent">{channel.cost}</span>
              </div>
              <p className="mt-0.5">{channel.detail}</p>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Канал по времени">
        <p className="mb-2">
          Задержка ответа измеряется на стороне клиента: значение кодируется в числе
          миллисекунд паузы.
        </p>
        <table className="w-full font-mono text-[12px]">
          <tbody>
            {pgRest.timing.map(([label, seconds]) => (
              <tr key={label} className="border-b border-border/60">
                <td className="py-1 pr-4 text-muted-foreground">{label}</td>
                <td className="py-1 text-right text-foreground">{seconds}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Section>

      <Section title="Наблюдения">
        <ul className="divide-y divide-border/60">
          {pgRest.evidence.map((item) => (
            <li key={item.label} className="py-2">
              <span className="font-mono text-[12px] text-foreground">{item.label}</span>
              <p className="mt-0.5 break-words font-mono text-[11px] text-ok/85">
                {item.request}
              </p>
              <p className="mt-0.5">{item.observed}</p>
            </li>
          ))}
        </ul>
      </Section>
    </div>
  )
}

export function GrpRestDatabasePanel() {
  const db = pgRest.database
  const probes = Object.entries(db.keywordProbes)
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="База">
        <Defs
          rows={[
            ['Движок', db.engine],
            ['Имя базы', db.name],
            ['Таблиц', db.tables ? db.tables.toLocaleString('ru-RU') : '—'],
            ['Схем', db.schemaCount ? String(db.schemaCount) : '—'],
            ['Схемы', db.schemas ?? '—'],
          ]}
        />
        {db.provisional ? (
          <p className="mt-2 inline-block rounded-sm border border-warn/40 px-2 py-0.5 font-mono text-[11px] text-warn">
            числа предварительные — требуется пересчёт
          </p>
        ) : null}
        <p className="mt-2">{db.note}</p>
      </Section>

      {probes.length ? (
        <Section title="Пробы по именам таблиц">
          <p className="mb-2">
            Подстрока ищется в имени таблицы через pg_catalog.pg_tables — один запрос
            на подстроку.
          </p>
          <ul className="flex flex-wrap gap-1.5">
            {probes.map(([word, count]) => (
              <li
                key={word}
                className="rounded-sm bg-accent/40 px-1.5 py-0.5 font-mono text-[11px] text-foreground"
              >
                {word}
                <span className="text-muted-foreground"> {count}</span>
              </li>
            ))}
          </ul>
        </Section>
      ) : null}
    </div>
  )
}

export function GrpRestDataPanel() {
  const data = pgRest.dataset
  return (
    <div className="max-w-5xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Достижимая таблица">
        <Defs
          rows={[
            ['Таблица', data.table],
            ['Строк', data.rows.toLocaleString('ru-RU')],
            ['Физлиц', String(data.individuals)],
            ['Юрлиц', String(data.entities)],
          ]}
        />
        <p className="mt-2">{data.note}</p>
      </Section>

      <Section title="Поля строки">
        <ul className="divide-y divide-border/60">
          {data.fields.map((field) => (
            <li key={field} className="flex flex-wrap items-baseline gap-x-3 py-1">
              <span className="font-mono text-[12px] text-foreground">{field}</span>
              <span className="text-[12px] text-muted-foreground">
                {data.fieldNotes[field]}
              </span>
              <span className="font-mono text-[11px] text-muted-foreground">
                заполнено {data.filled[field]} из {data.rows}
              </span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Выборка строк">
        <div className="overflow-x-auto">
          <table className="w-full font-mono text-[11px]">
            <thead>
              <tr className="border-b border-border text-left text-muted-foreground">
                <th className="py-1 pr-3 font-normal">УНП</th>
                <th className="py-1 pr-3 font-normal">Наименование</th>
                <th className="py-1 pr-3 font-normal">Рег.</th>
                <th className="py-1 pr-3 font-normal">Адрес</th>
                <th className="py-1 font-normal">ИМНС</th>
              </tr>
            </thead>
            <tbody>
              {data.sample.map((row) => (
                <tr key={row.vunp} className="border-b border-border/50 align-top">
                  <td className="py-1 pr-3 text-foreground">{row.vunp}</td>
                  <td className="py-1 pr-3 text-foreground">{row.name}</td>
                  <td className="py-1 pr-3 text-muted-foreground">{row.dreg ?? '—'}</td>
                  <td className="py-1 pr-3 text-muted-foreground">{row.vpadres ?? '—'}</td>
                  <td className="py-1 text-muted-foreground">{row.vmns}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-2 font-mono text-[11px] text-muted-foreground">
          полная выгрузка — 209 строк в data/grp/pg_payerseek.json
        </p>
      </Section>
    </div>
  )
}

export function GrpRestLimitsPanel() {
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Границы канала">
        <ul className="list-disc space-y-1 pl-4">
          {pgRest.limits.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>

      <Section title="Недостижимо этим путём">
        <ul className="list-disc space-y-1 pl-4">
          {pgRest.unreachable.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>
    </div>
  )
}

export function GrpRestMethodPanel() {
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Метод">
        <ul className="divide-y divide-border/60">
          {pgRest.method.map((item) => (
            <li key={item} className="py-1.5 font-mono text-[12px] text-foreground">
              {item}
            </li>
          ))}
        </ul>
      </Section>
    </div>
  )
}
