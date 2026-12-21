import { useState } from 'react'
import {
  appSearch,
  finding,
  matrix,
  matrixMismatches,
  people,
  privileges,
  probeBodies,
  schemaTableRows,
  schemaTables,
  sourceQuery,
  speed,
} from '@/lib/grp'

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
          меняет набор полей ответа. Читаемые данные при этом ограничены не
          набором полей ответа, а правами учётной записи: условие исполняется
          как скалярный подзапрос, поэтому доступны и таблицы, которых запрос
          поиска не касается.
        </p>
      </Section>

      <Section title="Привилегии учётной записи">
        <Defs
          rows={[
            ['роли выданы', privileges.session.rolesGranted.join(', ')],
            ['роли в сессии', privileges.session.rolesEnabled.length ? privileges.session.rolesEnabled.join(', ') : 'нет — DBA выдана, но не включена'],
            ['привилегии сессии', privileges.session.privileges.join(', ')],
            ['проверено привилегий', String(privileges.checkedPrivileges)],
          ]}
        />
        <div className="mt-3 overflow-x-auto rounded-md border border-border">
          <table className="w-full min-w-[24rem] border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  Объект
                </th>
                <th scope="col" className="w-20 px-3 py-2 font-normal">
                  Доступ
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  Комментарий
                </th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(privileges.dictionary).map(([name, ok]) => (
                <tr key={name} className="border-t border-border/70">
                  <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{name}</td>
                  <td className={`px-3 py-1.5 ${ok ? 'text-foreground' : 'text-muted-foreground line-through'}`}>
                    {ok ? 'да' : 'нет'}
                  </td>
                  <td className="px-3 py-1.5 text-[11px] text-muted-foreground">
                    {name.startsWith('DBA') || name.startsWith('V$')
                      ? 'закрыто: роль DBA в сессии не включена'
                      : ok
                        ? 'доступно'
                        : 'закрыто'}
                  </td>
                </tr>
              ))}
              {Object.entries(privileges.executeGranted).map(([name, ok]) => (
                <tr key={name} className="border-t border-border/70">
                  <td className="px-3 py-1.5 whitespace-nowrap text-foreground">
                    EXECUTE {name}
                  </td>
                  <td className={`px-3 py-1.5 ${ok ? 'text-foreground' : 'text-muted-foreground line-through'}`}>
                    {ok ? 'да' : 'нет'}
                  </td>
                  <td className="px-3 py-1.5 text-[11px] text-muted-foreground">
                    {ok ? 'пакет исполняем' : 'пакет есть в SYS, но исполнение не выдано'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-[12px]">{privileges.note}</p>
        <p className="mt-2 text-[12px]">
          Объекты <code>SYS.UTL_FILE</code>, <code>UTL_HTTP</code>, <code>UTL_SMTP</code>,{' '}
          <code>UTL_TCP</code> и <code>DBMS_SCHEDULER</code> видны в{' '}
          <code>ALL_PROCEDURES</code>, но исполнение не выдано: прямой выход из базы
          через текущую сессию закрыт. Латентный риск — роль <code>DBA</code> выдана
          учётной записи в словаре, и при переподключении с включённой ролью инъекция
          получит возможности всей базы.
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
      'Доступность представлений проверяется подстановкой имени представления в условие: несуществующее имя роняет SQL (ORA-00904), существующее даёт валидный запрос. Так найдены USER_TABLES, USER_TAB_COLUMNS и другие. Позже уточнено: закрыты не представления, а отдельные атрибуты — TABLE_ID и OBJECT_ID не читаются, тогда как TABLE_NAME и COLUMN_NAME в ALL_TAB_COLS отдают значения, и имя колонки проверяется точным условием.',
    ],
    [
      'D',
      'Область видимости',
      'Имена колонок перебираются списком: валидное имя в области внешнего запроса даёт истинное условие. Так найдены UNP (поле инъекции), FULL_NAME (хвост запроса) и STATE — все три в REESTRFL_RN, значит внешний запрос читает реестр физлиц напрямую.',
    ],
    [
      'E',
      'Извлечение',
      'Значения читаются выражениями над скалярными подзапросами: COUNT — двоичным поиском через BETWEEN, строки — посимвольно через SUBSTR и сужение множества кандидатов. Ограничение в 100 байт на payload задаёт размер условия.',
    ],
    [
      'F',
      'Оценка объёма',
      'Таблица поиска найдена по единственной колонке FULL_NAME: REESTRFL_RN, 10 598 420 строк и 7 колонок. Счётчики по таблицам реестра дают масштаб выборки. Прежний вывод об недостижимости имён таблиц снят: имя не читается посимвольно (адрес не помещается в лимит поля), но проверяется на существование, и по словарю перечисляется полный инвентарь.',
    ],
    [
      'G',
      'Полное перечисление',
      'Диапазон УНП разбит на 96 цепочек, каждая ищет следующее значение окном от последнего найденного. Когда цепочка доходит до конца своего участка, новых УНП не остаётся — перечисление полное. Собрано 1174 записи реестра; счётчики по самой таблице дают 10 598 420 строк, то есть приложение показывает лишь часть строк даже по точному УНП.',
    ],
    [
      'H',
      'Чтение исходников',
      'Текст приложения лежит в USER_SOURCE и читается тем же каналом: условие подставляется в значение поля, а различие ответов даёт один бит. Строка собирается посимвольно (TEXT — тип LONG, поэтому работает только двухаргументный SUBSTR и скалярный подзапрос с ROWNUM), а локатором служит проверка вхождения имени. Так найдены строки запроса 514, 520, 574 и 580 и подтверждены имена колонок PASP, UNP, CODE, YEAR, DOC, ADR, FIO и REG.',
    ],
    [
      'I',
      'Инвентарь схемы',
      `Имена таблиц перечисляются обходом префиксов по словарю: условие проверяет попадание имени в диапазон [P+c, P+c+1), где c — очередной символ, поэтому диапазон упорядочен и каждый символ находится перебором алфавита. Перечислено ${schemaTables.count} таблиц, счётчики колонок и строк сняты делением отрезка пополам.`,
    ],
    [
      'J',
      'Состав колонок из DDL',
      'Состав колонок каждой таблицы читается прямо из DDL: DBMS_METADATA.GET_DDL отдаёт текст, в котором имена колонок стоят в кавычках. Позиции кавычек находятся сканированием позиций условием «в позиции p стоит кавычка» — оно помещается в лимит поля при любом имени таблицы, тогда как сравнение «не дальше позиции» требует формы BETWEEN и для длинных имён уже не помещается. Участок между кавычками читается по раундам: раунд — один символ-кандидат сразу по всем ещё непрочитанным позициям, поэтому запросов ровно столько, сколько нужно, а раундов единицы.',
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
          <li className="text-foreground">tools/grp/harvest.py — конвейер выгрузки: поиск УНП и чтение ФИО одновременно</li>
          <li className="text-foreground">tools/grp/bench_mix.py — пропускная способность сервиса при разном числе соединений</li>
          <li className="text-foreground">tools/grp/channel_probe.py — сколько бит несёт один ответ</li>
          <li className="text-foreground">tools/grp/validate_fast.py — сверка быстрого чтения с уже собранными записями</li>
          <li className="text-foreground">tools/grp/subject_row.py — строка субъекта целиком: адресация по УНП, побайтное чтение полей</li>
          <li className="text-foreground">tools/grp/shape.py — форма схемы: распределение таблиц и колонок по первой букве имени</li>
          <li className="text-foreground">tools/grp/inventory.py — оракул, счётчики, извлечение текста; count_of подтверждает результат точным условием</li>
          <li className="text-foreground">tools/grp/bench_capacity.py — ёмкость сервиса: соединение на поток, первые запросы не считаются</li>
          <li className="text-foreground">tools/grp/report_people.py — сборка данных раздела «Выгрузка» из выгрузки и итога прогона</li>
          <li className="text-foreground">tools/grp/src_read.py — чтение строк USER_SOURCE через булев канал (TEXT — тип LONG, скалярный подзапрос с ROWNUM)</li>
          <li className="text-foreground">tools/grp/src_pos.py — позиция имени колонки в строке запроса: двоичный поиск по INSTR</li>
          <li className="text-foreground">tools/grp/meta_tables.py — перечисление таблиц по словарю: обход префиксов с проверкой диапазона имён</li>
          <li className="text-foreground">tools/grp/schema_profile.py — счётчики колонок и строк по каждой таблице</li>
          <li className="text-foreground">tools/grp/tab_ddl_cols.py — состав колонок из DDL: локализация кавычек и посимвольное чтение</li>
          <li className="text-foreground">tools/grp/ddl_scan.py — состав колонок всех таблиц: сканирование позиций кавычек и чтение имён по раундам</li>
          <li className="text-foreground">tools/grp/report_columns.py — сборка данных раздела «Схема» из результата чтения DDL</li>
        </ul>
      </Section>
    </div>
  )
}

export function GrpAppSearchPanel() {
  const doc = appSearch
  const fieldNames = ['поле 1', 'статус', 'ФИО', 'УНП']
  const blocks = [doc.modes, doc.pair, doc.injection, doc.errors]
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <p>{doc.summary}</p>

      <Section title={doc.card.title}>
        <p>{doc.card.detail}</p>
        <div className="mt-3 rounded-md border border-border bg-secondary/40 p-3 font-mono text-[12px]">
          <div className="text-muted-foreground">
            УНП {doc.card.example.unp} · {doc.card.example.name}
          </div>
          <dl className="mt-2 grid gap-1 sm:grid-cols-2">
            {doc.card.example.fields.map((field, index) => (
              <div key={fieldNames[index]} className="flex gap-2">
                <dt className="w-16 shrink-0 text-muted-foreground">{fieldNames[index]}</dt>
                <dd className="text-foreground">{field || '—'}</dd>
              </div>
            ))}
          </dl>
          <div className="mt-2 text-muted-foreground">ответ {doc.card.example.bytes} байт</div>
        </div>
      </Section>

      {blocks.map((block) => (
        <Section key={block.title} title={block.title}>
          <p>{block.detail}</p>
          <div className="mt-3 overflow-hidden rounded-md border border-border">
            <table className="w-full border-collapse font-mono text-[12px]">
              <thead>
                <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                  <th scope="col" className="px-3 py-2 font-normal">
                    проба
                  </th>
                  <th scope="col" className="px-3 py-2 font-normal">
                    запрос
                  </th>
                  <th scope="col" className="px-3 py-2 font-normal">
                    байт
                  </th>
                  <th scope="col" className="px-3 py-2 font-normal">
                    вывод
                  </th>
                </tr>
              </thead>
              <tbody>
                {block.rows.map((row) => (
                  <tr key={row.case} className="border-t border-border/70">
                    <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{row.case}</td>
                    <td className="px-3 py-1.5 text-muted-foreground">{row.request ?? '—'}</td>
                    <td className="px-3 py-1.5 tabular-nums text-muted-foreground">{row.bytes}</td>
                    <td className="px-3 py-1.5 text-muted-foreground">{row.verdict}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>
      ))}

      <Section title={doc.density.title}>
        <p>{doc.density.detail}</p>
        <ul className="mt-3 space-y-1 font-mono text-[12px]">
          {doc.density.blocks.map((block) => (
            <li key={block.prefix} className="flex items-baseline gap-3">
              <span className="w-16 shrink-0 text-foreground">УНП {block.prefix}…</span>
              <span className="w-28 shrink-0 tabular-nums text-muted-foreground">
                {block.records} записей
              </span>
              <span className="tabular-nums text-muted-foreground">
                {block.density} значений на запись
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-3 font-mono text-[12px] text-muted-foreground">
          всего {doc.density.records} записей в {doc.density.clusters} кластерах, окно поиска не
          меньше {doc.density.window} значений
        </p>
      </Section>

      <Section title="Текст приложения">
        <p>{sourceQuery.summary}</p>
        <div className="mt-3 grid gap-2 sm:grid-cols-3">
          <div className="rounded-md border border-border bg-secondary/40 px-3 py-2">
            <div className="font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              строк с SELECT
            </div>
            <div className="font-mono text-[18px] leading-tight tabular-nums text-foreground">
              {sourceQuery.scan.selectLines}
            </div>
            <div className="font-mono text-[10px] text-muted-foreground">
              в USER_SOURCE, строки 1…1200
            </div>
          </div>
          <div className="rounded-md border border-border bg-secondary/40 px-3 py-2">
            <div className="font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              проб по токену
            </div>
            <div className="font-mono text-[18px] leading-tight tabular-nums text-foreground">
              {sourceQuery.candidates.probes}
            </div>
            <div className="font-mono text-[10px] text-muted-foreground">
              {sourceQuery.candidates.seconds} с · {sourceQuery.candidates.checked} имён
            </div>
          </div>
          <div className="rounded-md border border-border bg-secondary/40 px-3 py-2">
            <div className="font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              строки запроса
            </div>
            <div className="font-mono text-[18px] leading-tight tabular-nums text-foreground">
              {sourceQuery.scan.queryLines.join(' · ')}
            </div>
            <div className="font-mono text-[10px] text-muted-foreground">
              SELECT и IDENT на одной строке
            </div>
            {sourceQuery.scan.reestrflLines?.length ? (
              <div className="font-mono text-[10px] text-muted-foreground">
                с REESTRFL: {sourceQuery.scan.reestrflLines.join(' · ')}
              </div>
            ) : null}
          </div>
        </div>
        <div className="mt-3 overflow-hidden rounded-md border border-border">
          <table className="w-full border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  правило
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  что показано
                </th>
              </tr>
            </thead>
            <tbody>
              {sourceQuery.rules.map((rule) => (
                <tr key={rule.claim} className="border-t border-border/70 align-top">
                  <td className="px-3 py-1.5 text-foreground">{rule.claim}</td>
                  <td className="px-3 py-1.5 text-muted-foreground">{rule.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="mt-3 overflow-hidden rounded-md border border-border">
          <table className="w-full border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  строка
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  объект
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  адрес
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  позиции
                </th>
              </tr>
            </thead>
            <tbody>
              {sourceQuery.rows.map((row) => (
                <tr key={`${row.line}-${row.marker}`} className="border-t border-border/70 align-top">
                  <td className="px-3 py-1.5 text-foreground">{row.line}</td>
                  <td className="px-3 py-1.5 text-foreground">{row.object || '—'}</td>
                  <td className="px-3 py-1.5 text-muted-foreground">{row.address}</td>
                  <td className="px-3 py-1.5 text-muted-foreground">
                    {row.positions.map((pos) => (
                      <span key={pos.token} className="block">
                        {pos.token} · {pos.pos ?? '—'} — {pos.note}
                      </span>
                    ))}
                    {row.text ? (
                      <span className="mt-1 block text-foreground">{row.text}</span>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="mt-3 overflow-hidden rounded-md border border-border">
          <table className="w-full border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  строка
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  имена колонок
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  смысл
                </th>
              </tr>
            </thead>
            <tbody>
              {sourceQuery.tokens.map((row) => (
                <tr key={row.line} className="border-t border-border/70">
                  <td className="px-3 py-1.5 text-foreground">{row.line}</td>
                  <td className="px-3 py-1.5 text-foreground">{row.found.join(', ')}</td>
                  <td className="px-3 py-1.5 text-muted-foreground">{row.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {sourceQuery.lines.length ? (
          <div className="mt-3 overflow-hidden rounded-md border border-border">
            <table className="w-full border-collapse font-mono text-[12px]">
              <thead>
                <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                  <th scope="col" className="px-3 py-2 font-normal">
                    строка
                  </th>
                  <th scope="col" className="px-3 py-2 font-normal">
                    текст
                  </th>
                  <th scope="col" className="px-3 py-2 font-normal">
                    цена
                  </th>
                </tr>
              </thead>
              <tbody>
                {sourceQuery.lines.map((row) => (
                  <tr key={row.line} className="border-t border-border/70">
                    <td className="px-3 py-1.5 text-foreground">{row.line}</td>
                    <td className="px-3 py-1.5 whitespace-pre text-foreground">{row.text}</td>
                    <td className="px-3 py-1.5 text-muted-foreground">{row.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
        <p className="mt-3">
          Путь к неназванным колонкам открыт: текст запроса лежит в USER_SOURCE и
          читается тем же каналом, что и данные строки. Различие ответов — один
          бит, поэтому строка собирается посимвольно, а локатором служит проверка
          вхождения имени: один запрос отвечает на вопрос «есть ли в строке слово{' '}
          <span className="font-mono text-foreground">UNP</span>». Строка 520
          принадлежит объекту{' '}
          <span className="font-mono text-foreground">ANS02001</span>: в ней{' '}
          <span className="font-mono text-foreground">UNP</span> стоит на позиции 52,{' '}
          <span className="font-mono text-foreground">YEAR</span> — на 70. Строка
          прочитана целиком — 92 знака за 4 651 пробу, и позиции имён сошлись с
          прочитанным текстом: это перекрёстная проверка метода.
        </p>
      </Section>
    </div>
  )
}

export function GrpPeoplePanel() {
  const [query, setQuery] = useState('')
  const run = people.run
  const rows = people.rows
  const needle = query.trim().toLowerCase()
  const visible = needle
    ? rows.filter(
        (row) =>
          row.full_name.toLowerCase().includes(needle) || row.unp.includes(needle)
      )
    : rows
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Выгрузка реестра">
        <p>
          Через слепой канал собрано{' '}
          <span className="font-mono text-foreground">{people.total}</span> записей реестра
          физических лиц: УНП и ФИО. Ни одна строка не оборвана —{' '}
          <span className="font-mono text-foreground">
            {people.complete ? 'проверка полноты пройдена' : 'есть обрывы'}
          </span>
          . Длина ФИО — от {people.lengthMin} до {people.lengthMax} знаков, в среднем{' '}
          {people.lengthAvg}. Перечисление полное: 96 цепочек покрыли диапазон УНП целиком и
          дошли до его конца, поэтому новых записей в видимой приложению выборке больше нет.
        </p>
        {run && run.recordsPerMinute ? (
          <dl className="mt-3 grid gap-x-4 gap-y-1 font-mono text-[12px] sm:grid-cols-[13rem_1fr]">
            <dt className="text-muted-foreground">темп</dt>
            <dd className="text-foreground">
              {run.recordsPerMinute} записей/мин, {run.requestsPerSecond} запросов/с
            </dd>
            <dt className="text-muted-foreground">цена записи</dt>
            <dd className="text-foreground">
              {run.requestsPerRecord} запросов — поиск {run.searchPerRecord}, чтение{' '}
              {run.readPerRecord}
            </dd>
            <dt className="text-muted-foreground">конфигурация</dt>
            <dd className="text-foreground">
              потоков зондов {run.config?.workers ?? '—'}, читателей{' '}
              {run.config?.readers ?? '—'}, цепочек {run.config?.chains ?? '—'}, лимит{' '}
              {run.config?.rate ?? '—'} запросов/с
            </dd>
          </dl>
        ) : null}
      </Section>

      {people.commonParts.length > 0 ? (
        <Section title="Частые части ФИО">
          <ul className="space-y-1 font-mono text-[12px]">
            {people.commonParts.map((part) => (
              <li key={part.name} className="flex items-center gap-2">
                <span className="w-40 truncate text-foreground">{part.name}</span>
                <span className="h-1 flex-1 overflow-hidden rounded-full bg-border">
                  <span
                    className="block h-full bg-ok/70"
                    style={{
                      width: `${Math.max(
                        4,
                        Math.round((part.count / people.commonParts[0].count) * 100)
                      )}%`,
                    }}
                  />
                </span>
                <span className="w-8 shrink-0 text-right tabular-nums text-muted-foreground">
                  {part.count}
                </span>
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      <Section title="Записи">
        <div className="mb-2 flex flex-wrap items-center gap-3">
          <label className="sr-only" htmlFor="grp-people-filter">
            Фильтр по ФИО или УНП
          </label>
          <input
            id="grp-people-filter"
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Фильтр по ФИО или УНП"
            className="w-full max-w-xs rounded-md border border-border bg-background px-3 py-1.5 font-mono text-[12px] text-foreground outline-none placeholder:text-muted-foreground focus:border-accent"
          />
          <span className="font-mono text-[11px] text-muted-foreground">
            {visible.length} из {rows.length}
          </span>
        </div>
        <div className="max-h-[60vh] overflow-auto rounded-md border border-border">
          <table className="w-full border-collapse font-mono text-[12px]">
            <thead className="sticky top-0 z-10">
              <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase backdrop-blur">
                <th scope="col" className="px-3 py-2 font-normal">
                  УНП
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  ФИО
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  снято
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.map((row) => (
                <tr key={row.unp} className="border-t border-border/70 hover:bg-accent/40">
                  <td className="px-3 py-1.5 whitespace-nowrap tabular-nums text-muted-foreground">
                    {row.unp}
                  </td>
                  <td className="px-3 py-1.5 text-foreground">{row.full_name}</td>
                  <td className="px-3 py-1.5 whitespace-nowrap tabular-nums text-muted-foreground">
                    {row.at?.slice(0, 19).replace('T', ' ') ?? '—'}
                  </td>
                </tr>
              ))}
              {visible.length === 0 ? (
                <tr>
                  <td
                    colSpan={3}
                    className="px-3 py-4 text-center text-muted-foreground"
                  >
                    Ничего не найдено
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </Section>
    </div>
  )
}

export function GrpSpeedPanel() {
  const maxRps = Math.max(...speed.capacity.points.map((p) => p.rps))
  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Предел канала">
        <p>{speed.channel.summary}</p>
        <div className="mt-3 overflow-hidden rounded-md border border-border">
          <table className="w-full border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/95 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  проба
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  байт
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  вывод
                </th>
              </tr>
            </thead>
            <tbody>
              {speed.channel.probes.map((probe) => (
                <tr key={probe.case} className="border-t border-border/70">
                  <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{probe.case}</td>
                  <td className="px-3 py-1.5 tabular-nums text-muted-foreground">
                    {probe.bytes}
                  </td>
                  <td className="px-3 py-1.5 text-muted-foreground">{probe.verdict}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section title="Ёмкость сервиса">
        <p>{speed.capacity.summary}</p>
        <ul className="mt-3 space-y-1.5 font-mono text-[12px]">
          {speed.capacity.points.map((point) => (
            <li key={point.workers} className="flex items-center gap-2">
              <span className="w-24 shrink-0 tabular-nums text-muted-foreground">
                {point.workers} соединений
              </span>
              <span className="h-2 flex-1 overflow-hidden rounded-full bg-border">
                <span
                  className="block h-full bg-accent"
                  style={{ width: `${Math.max(4, Math.round((point.rps / maxRps) * 100))}%` }}
                />
              </span>
              <span className="w-20 shrink-0 text-right tabular-nums whitespace-nowrap text-foreground">
                {point.rps} зап/с
              </span>
              <span className="w-14 shrink-0 text-right tabular-nums whitespace-nowrap text-muted-foreground">
                {point.p50} с
              </span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Было — стало">
        <ul className="space-y-2 font-mono text-[12px]">
          {speed.stages.map((stage) => (
            <li key={stage.id} className="border-t border-border/70 pt-2">
              <div className="flex flex-wrap items-baseline gap-x-3">
                <span className="rounded-sm bg-accent px-1.5 py-0.5 text-[11px] text-ok">
                  {stage.id}
                </span>
                <span className="text-foreground">{stage.name}</span>
                <span className="tabular-nums text-muted-foreground">
                  {stage.recordsPerMinute} записей/мин · {stage.requestsPerRecord} запросов на
                  запись · {stage.requestsPerSecond} запросов/с
                </span>
              </div>
              <p className="mt-1 font-sans text-muted-foreground">{stage.note}</p>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Бюджет запросов на запись">
        <dl className="grid gap-x-4 gap-y-1 font-mono text-[12px] sm:grid-cols-[13rem_1fr]">
          <dt className="text-muted-foreground">{speed.budget.search.title}</dt>
          <dd className="text-foreground">
            {speed.budget.search.requests} запросов — {speed.budget.search.detail}
          </dd>
          <dt className="text-muted-foreground">{speed.budget.read.title}</dt>
          <dd className="text-foreground">
            {speed.budget.read.requests} запросов — {speed.budget.read.detail}
          </dd>
          <dt className="text-muted-foreground">{speed.budget.floor.title}</dt>
          <dd className="text-foreground">
            {speed.budget.floor.requests} запросов — {speed.budget.floor.detail}
          </dd>
        </dl>
      </Section>

      <Section title="Конвейер">
        <p>{speed.pipeline.summary}</p>
        <ol className="mt-3 space-y-1.5 font-mono text-[12px]">
          {speed.pipeline.steps.map((step, index) => (
            <li key={step.title} className="flex gap-3">
              <span className="shrink-0 text-muted-foreground">{index + 1}</span>
              <span>
                <span className="text-foreground">{step.title}</span>{' '}
                <span className="text-muted-foreground">— {step.detail}</span>
              </span>
            </li>
          ))}
        </ol>
        <p className="mt-3 font-mono text-[12px] text-muted-foreground">
          раздельные бюджеты темпа: поиск {speed.pipeline.budgetSplit.search}%, чтение{' '}
          {speed.pipeline.budgetSplit.read}%
        </p>
      </Section>
    </div>
  )
}

const PII_MARKERS: Array<[string, string]> = [
  ['UNP', 'идентификатор субъекта'],
  ['FULL_NAME', 'ФИО'],
  ['PASP', 'паспортные данные'],
  ['PASSINF', 'паспортные данные'],
  ['FZL', 'ФИО'],
  ['FIO', 'ФИО'],
  ['NAIMF', 'наименование физлица'],
  ['ADR', 'адрес'],
  ['KONTAKT', 'контактные данные'],
  ['NOMREG', 'номер государственной регистрации'],
  ['EMAIL', 'электронная почта'],
  ['CLN', 'идентификационный номер'],
]

export function GrpTablesPanel() {
  const [filter, setFilter] = useState('')
  const rows = schemaTableRows()
  const query = filter.trim().toUpperCase()
  const visible = query ? rows.filter((row) => row.name.includes(query)) : rows

  const columnsTotal = rows.reduce((sum, row) => sum + (row.columns ?? 0), 0)
  const rowsTotal = rows.reduce((sum, row) => sum + (row.rows ?? 0), 0)
  const measured = rows.filter((row) => row.rows !== null).length
  const withColumns = rows.filter((row) => row.identifiers.length > 0).length

  return (
    <div className="max-w-5xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Инвентарь схемы">
        <Defs
          rows={[
            ['Таблиц перечислено', String(schemaTables.count)],
            ['Колонок суммарно', columnsTotal ? columnsTotal.toLocaleString('ru-RU') : '—'],
            ['Строк в измеренных таблицах', rowsTotal ? rowsTotal.toLocaleString('ru-RU') : '—'],
            ['Таблиц с объёмом', `${measured} из ${rows.length}`],
            ['Таблиц с составом колонок', `${withColumns} из ${rows.length}`],
          ]}
        />
        <p className="mt-2">
          Имена таблиц получены перебором префиксов через слепой канал: условие
          проверяет попадание имени в диапазон <span className="font-mono">[P+c, P+c+1)</span>, а
          каждый символ проверяется отдельной пробой. Счётчики строк и колонок сняты
          тем же каналом делением отрезка пополам. Состав колонок прочитан из DDL
          каждой таблицы: позиции кавычек найдены сканированием позиций, имена
          прочитаны по раундам — раунд проверяет один символ-кандидат сразу по всем
          непрочитанным позициям.
        </p>
      </Section>

      <Section title="Фильтр">
        <input
          type="search"
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
          placeholder="имя таблицы, например REESTRFL"
          aria-label="Фильтр по имени таблицы"
          className="w-full max-w-sm rounded-md border border-border bg-background px-3 py-1.5 font-mono text-[12px] text-foreground placeholder:text-muted-foreground focus:border-accent focus:outline-none"
        />
        <p className="mt-1 font-mono text-[11px] text-muted-foreground">
          показано {visible.length} из {rows.length}
        </p>
      </Section>

      <Section title="Таблицы">
        <ul className="divide-y divide-border/60">
          {visible.map((row) => (
            <li key={row.name} className="py-2">
              <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                <span className="font-mono text-[12px] text-foreground">{row.name}</span>
                <span className="font-mono text-[11px] text-muted-foreground">
                  колонок {row.columns ?? '—'} · строк{' '}
                  {row.rows !== null ? row.rows.toLocaleString('ru-RU') : '—'}
                </span>
              </div>
              {row.identifiers.length ? (
                <ul className="mt-1 flex flex-wrap gap-1">
                  {row.identifiers.map((identifier) => {
                    const upper = identifier.toUpperCase()
                    const marker = PII_MARKERS.find(([key]) => upper.includes(key))
                    return (
                      <li
                        key={identifier}
                        title={marker ? marker[1] : undefined}
                        className={`rounded-sm px-1.5 py-0.5 font-mono text-[11px] ${
                          marker
                            ? 'bg-critical-dim/40 text-critical'
                            : 'bg-accent/40 text-foreground'
                        }`}
                      >
                        {identifier}
                        {row.types[identifier] ? (
                          <span className="text-muted-foreground"> {row.types[identifier]}</span>
                        ) : null}
                      </li>
                    )
                  })}
                </ul>
              ) : null}
            </li>
          ))}
        </ul>
        {!visible.length ? (
          <p className="font-mono text-[12px]">таблиц по фильтру нет</p>
        ) : null}
      </Section>
    </div>
  )
}
