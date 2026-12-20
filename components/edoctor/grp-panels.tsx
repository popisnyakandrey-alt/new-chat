import { finding, matrix, matrixMismatches, probeBodies } from '@/lib/grp'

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
    <dl className="grid gap-x-4 gap-y-1 font-mono text-[12px] sm:grid-cols-[11rem_1fr]">
      {rows.map(([term, value]) => (
        <div key={term} className="contents">
          <dt className="text-muted-foreground">{term}</dt>
          <dd className="break-words text-foreground">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

export function GrpFindingPanel() {
  const f = finding
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <div className="rounded-md border border-critical/40 bg-critical-dim/30 p-4">
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span className="rounded-sm bg-critical px-2 py-0.5 font-mono text-[11px] font-medium text-background">
            {f.severity}
          </span>
          <span className="font-mono text-[12px] text-foreground">
            {f.id} — неаутентифицированная blind boolean SQLi в GWT-RPC
          </span>
        </div>
        <p>{f.summary}</p>
      </div>

      <Section title="Вектор">
        <Defs
          rows={[
            ['Хост', f.host],
            ['Эндпоинт', f.endpoint],
            ['Протокол', f.protocol],
            ['DTO', f.vector.dto],
            ['Поле', `${f.vector.fieldPosition} — ${f.vector.field}`],
            ['Безопасно', f.vector.safeField],
            ['Шаблон', f.vector.template],
            ['Аутентификация', f.auth],
            ['Съём', f.capturedAt],
          ]}
        />
        <div className="mt-3">
          <p className="mb-1 font-mono text-[11px] text-muted-foreground">Заголовки запроса</p>
          <ul className="space-y-0.5 font-mono text-[11px] text-ok/85">
            {f.vector.headers.map((h) => (
              <li key={h}>{h}</li>
            ))}
          </ul>
        </div>
        <div className="mt-3">
          <p className="mb-1 font-mono text-[11px] text-muted-foreground">Кадр GWT-RPC</p>
          <pre className="overflow-x-auto rounded-md border border-border bg-secondary/50 p-3 font-mono text-[11px] leading-relaxed whitespace-pre-wrap text-ok/85">
            {f.vector.frame}
          </pre>
        </div>
      </Section>

      <Section title="Влияние">
        <ul className="list-disc space-y-1.5 pl-5">
          {f.impact.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>

      <Section title="Рекомендации">
        <ul className="list-disc space-y-1.5 pl-5">
          {f.fix.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>
    </div>
  )
}

export function GrpOraclePanel() {
  const f = finding
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Оракул">
        <div className="overflow-hidden rounded-md border border-border">
          <table className="w-full border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  Условие
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  Ответ
                </th>
                <th scope="col" className="w-20 px-3 py-2 font-normal">
                  Байт
                </th>
                <th scope="col" className="w-24 px-3 py-2 font-normal">
                  Время
                </th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-t border-border/70">
                <td className="px-3 py-1.5 whitespace-nowrap text-foreground">истинно</td>
                <td className="px-3 py-1.5 text-ok">{f.oracle.true.marker}</td>
                <td className="px-3 py-1.5 text-ok">{f.oracle.true.bytes} B</td>
                <td className="px-3 py-1.5 text-ok">{f.oracle.true.seconds} с</td>
              </tr>
              <tr className="border-t border-border/70">
                <td className="px-3 py-1.5 whitespace-nowrap text-foreground">ложно</td>
                <td className="px-3 py-1.5 text-warn">{f.oracle.false.marker}</td>
                <td className="px-3 py-1.5 text-warn">{f.oracle.false.bytes} B</td>
                <td className="px-3 py-1.5 text-warn">{f.oracle.false.seconds} с</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className="mt-2">{f.oracle.note}</p>
      </Section>

      <Section title="Сборка payload">
        <Defs
          rows={[
            ['Форма', f.payload.rule],
            ['Приоритет AND', f.payload.precedence],
            ['Лимит поля', `${f.payload.limitBytes} B — ${f.payload.limitNote}`],
          ]}
        />
        {f.payload.masking ? (
          <p className="mt-2">{f.payload.masking}</p>
        ) : null}
      </Section>

      <Section title="Алфавит payload">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <p className="mb-1 font-mono text-[11px] text-ok">проходит</p>
            <ul className="space-y-0.5 font-mono text-[11px]">
              {f.payload.works.map((item) => (
                <li key={item}>+ {item}</li>
              ))}
            </ul>
          </div>
          <div>
            <p className="mb-1 font-mono text-[11px] text-critical">отбрасывается</p>
            <ul className="space-y-0.5 font-mono text-[11px]">
              {f.payload.blocked.map((item) => (
                <li key={item}>− {item}</li>
              ))}
            </ul>
          </div>
        </div>
      </Section>
    </div>
  )
}

export function GrpMatrixPanel() {
  const mismatches = matrixMismatches(matrix.rows)
  return (
    <div className="max-w-5xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <p>
        Матрица проб снята с живого сервиса {matrix.generatedAt}. Метод: {matrix.method}.
        Истинное условие — <span className="font-mono text-ok">{matrix.oracle.true}</span>, ложное —{' '}
        <span className="font-mono text-warn">{matrix.oracle.false}</span>.
        {mismatches.length === 0 ? (
          ' Все ожидаемые исходы совпали с наблюдаемыми.'
        ) : (
          ` Расхождений с ожиданием: ${mismatches.length}.`
        )}
      </p>
      <div className="overflow-x-auto rounded-md border border-border">
        <table className="w-full border-collapse font-mono text-[12px]">
          <thead>
            <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              <th scope="col" className="px-3 py-2 font-normal">
                Проба
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Payload
              </th>
              <th scope="col" className="w-24 px-3 py-2 font-normal">
                Ожид.
              </th>
              <th scope="col" className="w-24 px-3 py-2 font-normal">
                Факт
              </th>
              <th scope="col" className="w-20 px-3 py-2 font-normal">
                Время
              </th>
              <th scope="col" className="w-20 px-3 py-2 font-normal">
                Байт
              </th>
            </tr>
          </thead>
          <tbody>
            {matrix.rows.map((row) => {
              const mismatch = row.expected !== 'ошибка' && row.expected !== row.observed
              return (
                <tr
                  key={row.label}
                  className={`border-t border-border/70 ${mismatch ? 'bg-critical-dim/30' : ''}`}
                >
                  <td className="px-3 py-1.5 text-foreground">{row.label}</td>
                  <td className="px-3 py-1.5 whitespace-nowrap text-ok/90">{row.payload}</td>
                  <td className="px-3 py-1.5 text-muted-foreground">{row.expected}</td>
                  <td className={`px-3 py-1.5 ${mismatch ? 'text-critical' : 'text-foreground'}`}>
                    {row.observed}
                  </td>
                  <td className="px-3 py-1.5">{row.seconds.toFixed(2)} с</td>
                  <td className="px-3 py-1.5">{row.bytes} B</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export function GrpBodiesPanel() {
  return (
    <div className="max-w-5xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <p>
        Сырые ответы сервиса на характерные пробы, снято {probeBodies.generatedAt}.
        Каждый ответ отличается и по длине, и по времени — это и есть второй,
        независимый канал оракула.
      </p>
      <div className="overflow-x-auto rounded-md border border-border">
        <table className="w-full border-collapse font-mono text-[12px]">
          <thead>
            <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              <th scope="col" className="px-3 py-2 font-normal">
                Проба
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Payload
              </th>
              <th scope="col" className="w-16 px-3 py-2 font-normal">
                Код
              </th>
              <th scope="col" className="w-20 px-3 py-2 font-normal">
                Байт
              </th>
              <th scope="col" className="w-20 px-3 py-2 font-normal">
                Время
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Тело ответа
              </th>
            </tr>
          </thead>
          <tbody>
            {probeBodies.rows.map((row) => (
              <tr key={row.label} className="border-t border-border/70 align-top">
                <td className="px-3 py-1.5 text-foreground">{row.label}</td>
                <td className="px-3 py-1.5 whitespace-nowrap text-ok/90">{row.payload}</td>
                <td
                  className={`px-3 py-1.5 ${row.status === 200 ? 'text-ok' : 'text-critical'}`}
                >
                  {row.status}
                </td>
                <td className="px-3 py-1.5">{row.bytes} B</td>
                <td className="px-3 py-1.5">{row.seconds.toFixed(2)} с</td>
                <td className="px-3 py-1.5 break-all text-[11px] text-muted-foreground">
                  {row.body}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export function GrpSchemaPanel() {
  const d = finding.database
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Движок и схема">
        <Defs
          rows={[
            ['СУБД', d.engine],
            ['Признаки', d.engineEvidence],
            ['Таблиц в схеме', String(d.schemaTables)],
            ['Словарь данных', d.dictionaryReadable ? 'доступен целиком' : 'закрыт'],
            ['Колонка поиска', d.searchedColumn],
            ...(d.scopeColumns ? ([['В области запроса', d.scopeColumns]] as Array<[string, React.ReactNode]>) : []),
          ]}
        />
        <p className="mt-2">{d.note}</p>
      </Section>

      {d.searchedTable ? (
        <Section title="Объём данных">
          <Defs
            rows={[
              ['Таблиц в схеме', String(d.schemaTables)],
              ['Таблиц с колонкой UNP', d.tablesWithUnp ? String(d.tablesWithUnp) : '—'],
              ['Таблиц с колонкой FULL_NAME', d.tablesWithFullName ? String(d.tablesWithFullName) : '—'],
              ['Таблица поиска', d.searchedTable],
              ['Строк в таблице', d.searchedRows ? d.searchedRows.toLocaleString('ru-RU') : '—'],
              ['Колонок в таблице', d.searchedColumns ? String(d.searchedColumns) : '—'],
            ]}
          />
          {d.scopeNote ? <p className="mt-2">{d.scopeNote}</p> : null}
          {d.rowsNote ? <p className="mt-1">{d.rowsNote}</p> : null}
        </Section>
      ) : null}

      {d.sampledTables && d.sampledTables.length ? (
        <Section title="Таблицы схемы (выборка)">
          <ul className="grid gap-x-4 gap-y-0.5 font-mono text-[12px] sm:grid-cols-3">
            {d.sampledTables.map((name) => (
              <li key={name} className="text-foreground">
                {name}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      <Section title="Что это значит">
        <p>
          Слепой канал даёт бит за запрос, поэтому ограничение частоты запросов не помогает:
          любое выражение SELECT восстанавливается за конечное число запросов. Доступность
          представлений словаря данных означает, что атакующий получает не отдельные записи,
          а полное описание базы — от перечня таблиц до произвольных значений полей.
        </p>
      </Section>
    </div>
  )
}

export function GrpContourPanel() {
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Соседний контур">
        <dl className="space-y-2">
          {finding.contour.map((item) => (
            <div key={item.path}>
              <dt className="font-mono text-[12px] text-foreground">{item.path}</dt>
              <dd className="text-[12px]">{item.note}</dd>
            </div>
          ))}
        </dl>
      </Section>
      <Section title="Границы доступа">
        <p>
          Наружу отдаётся только поиск: инъекция снимает требование знать УНП, но не
          меняет набор полей ответа. Персональные данные читаются в объёме таблицы,
          на которую опирается поиск, — это и определяет масштаб утечки.
        </p>
      </Section>
    </div>
  )
}

export function GrpMethodPanel() {
  const steps: Array<[string, string, string]> = [
    [
      'A',
      'Снятие кадра',
      'Кадр GWT-RPC повторяется из HAR без изменений: меняются только значения полей DTO. Поле УНП — 14-е значение, ФИО — 13-е.',
    ],
    [
      'B',
      'Калибровка оракула',
      'Пара «ложное условие — истинное условие» на живом сервисе: ложь даёт ActionException за 0.57 с, истина — //OK за 1.3–2.5 с. Различие подтверждено на матрице из 24 проб.',
    ],
    [
      'C',
      'Разведка словаря',
      'Доступность представлений проверяется подстановкой имени представления в условие: несуществующее имя роняет SQL (ORA-00904), существующее даёт валидный запрос. Так найдены USER_TABLES, USER_TAB_COLUMNS и другие.',
    ],
    [
      'D',
      'Область видимости',
      'Имена колонок перебираются списком: валидное имя в области внешнего запроса даёт истинное условие. Так найдены UNP (поле инъекции) и FULL_NAME (хвост запроса) — это указало на JOIN реестра физлиц с таблицей УНП.',
    ],
    [
      'E',
      'Извлечение',
      'Значения читаются выражениями над скалярными подзапросами: COUNT — двоичным поиском через BETWEEN, строки — посимвольно через SUBSTR и сужение множества кандидатов. Ограничение в 100 байт на payload задаёт размер условия.',
    ],
    [
      'F',
      'Оценка объёма',
      'Таблица поиска найдена по единственной колонке FULL_NAME: REESTRFL_RN, 10 598 420 строк и 7 колонок. Счётчики по таблицам реестра дают масштаб выборки; извлечение имён и колонок идёт тем же каналом и ограничено лимитом длины payload.',
    ],
  ]
  return (
    <div className="max-w-4xl space-y-4">
      {steps.map(([phase, title, detail]) => (
        <section key={phase} className="border-t border-border pt-4">
          <div className="mb-2 flex items-baseline gap-3">
            <span className="rounded-sm bg-accent px-1.5 py-0.5 font-mono text-[11px] text-ok">
              {phase}
            </span>
            <h3 className="font-mono text-[13px] text-foreground">{title}</h3>
          </div>
          <p className="text-[13px] leading-relaxed text-muted-foreground">{detail}</p>
        </section>
      ))}
      <Section title="Инструменты">
        <ul className="space-y-0.5 font-mono text-[12px]">
          <li className="text-foreground">tools/grp/rpc.py — клиент GWT-RPC, кадр и одиночная проба</li>
          <li className="text-foreground">tools/grp/extract.py — оракул, матрица проб, извлечение числа и строки</li>
          <li className="text-foreground">tools/grp/recon.py — доступность словаря, колонки внешней таблицы</li>
          <li className="text-foreground">tools/grp/schema.py — таблицы, колонки и счётчики с учётом лимита payload</li>
          <li className="text-foreground">tools/grp/scope.py — перебор имён колонок в области видимости внешнего запроса</li>
          <li className="text-foreground">tools/grp/bodies.py — сырые ответы сервиса на характерные пробы</li>
          <li className="text-foreground">tools/grp/unp_probe.py — таблицы с колонкой UNP и счётчики по ним</li>
          <li className="text-foreground">tools/grp/search_table.py — поиск таблицы поиска по колонке FULL_NAME</li>
        </ul>
      </Section>
    </div>
  )
}
