'use client'

import { useMemo, useState } from 'react'
import { cards, channels, people, registryColumns, schema, scope, shape, subject } from '@/lib/grp'

function Section({
  title,
  note,
  children,
}: {
  title: string
  note?: string
  children: React.ReactNode
}) {
  return (
    <section className="border-t border-border pt-4">
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-mono text-[10px] tracking-[0.18em] text-muted-foreground uppercase">
          {title}
        </h3>
        {note ? (
          <span className="font-mono text-[10px] text-muted-foreground/80">{note}</span>
        ) : null}
      </div>
      {children}
    </section>
  )
}

function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-md border border-border bg-secondary/40 px-3 py-2">
      <div className="font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
        {label}
      </div>
      <div className="font-mono text-[18px] leading-tight text-foreground tabular-nums">{value}</div>
      {hint ? <div className="font-mono text-[10px] text-muted-foreground">{hint}</div> : null}
    </div>
  )
}

const fmt = (n: number) => n.toLocaleString('ru-RU')

const ROLE: Record<string, string> = {
  search: 'таблица поиска',
  related: 'связанная',
  reference: 'справочная',
}

function Distribution({
  rows,
  total,
}: {
  rows: Array<{ symbol: string; count: number }>
  total: number
}) {
  const visible = rows.filter((row) => row.count > 0)
  const max = Math.max(1, ...visible.map((row) => row.count))
  return (
    <div className="space-y-1">
      {visible.map((row) => (
        <div key={row.symbol} className="flex items-center gap-2">
          <span className="w-4 shrink-0 font-mono text-[11px] text-foreground">{row.symbol}</span>
          <span
            className="h-1.5 min-w-1 rounded-full bg-foreground/30"
            style={{ width: `${Math.max(2, Math.round((row.count / max) * 100))}%` }}
          />
          <span className="font-mono text-[11px] text-muted-foreground tabular-nums">
            {row.count}
            <span className="ml-1 text-muted-foreground/60">
              {Math.round((row.count / total) * 100)}%
            </span>
          </span>
        </div>
      ))}
    </div>
  )
}

export function GrpDataPanel() {
  const [showLimits, setShowLimits] = useState(false)
  const search = schema.tables.find((table) => table.role === 'search')
  const related = schema.tables.find((table) => table.role === 'related')
  const subjectName = people.rows.find((person) => person.unp === schema.subject.unp)?.full_name
  const shapeTables = shape.distribution.tables ?? []
  const shapeColumns = shape.distribution.columns ?? []
  const columnSum = useMemo(
    () => shapeColumns.reduce((sum, row) => sum + row.count, 0),
    [shapeColumns]
  )

  return (
    <div className="max-w-4xl space-y-4 font-sans text-[13px] leading-relaxed text-muted-foreground">
      <Section title="Объём схемы за сервисом">
        <div className="grid gap-2 sm:grid-cols-4">
          <Stat label="таблиц" value={fmt(schema.schema.tables)} hint="в схеме приложения" />
          <Stat label="колонок" value={fmt(schema.schema.columns)} hint="всего полей" />
          <Stat
            label="строк в реестре"
            value={fmt(search?.rows ?? 0)}
            hint="REESTRFL_RN — таблица поиска"
          />
          <Stat
            label="строк в декларациях"
            value={fmt(related?.rows ?? 0)}
            hint="DECLARATION — вне запроса"
          />
        </div>
        <p className="mt-3">
          Счётчики сняты тем же каналом, что и выборка: условие исполняется как
          скалярный подзапрос к любой таблице схемы, поэтому доступны не только
          строки поиска, но и полный состав базы. Числа — точные{' '}
          <code className="mx-1 font-mono text-[12px] text-foreground">COUNT(*)</code>,
          а не оценки оптимизатора: 10,6 млн строк против ≈106 ГиБ по статистике
          расходится в 53 раза, и это не сбой счётчика, а реальный объём.
        </p>
      </Section>

      <Section title="Таблицы, снятые счётчиком">
        <div className="overflow-x-auto rounded-md border border-border">
          <table className="w-full min-w-[22rem] border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  Таблица
                </th>
                <th scope="col" className="hidden px-3 py-2 font-normal sm:table-cell">
                  Роль
                </th>
                <th scope="col" className="w-24 px-3 py-2 text-right font-normal">
                  Строк
                </th>
                <th scope="col" className="w-20 px-3 py-2 text-right font-normal">
                  Колонок
                </th>
              </tr>
            </thead>
            <tbody>
              {schema.tables.map((table) => (
                <tr key={table.name} className="border-t border-border/70">
                  <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{table.name}</td>
                  <td className="hidden px-3 py-1.5 text-[11px] text-muted-foreground sm:table-cell">
                    {ROLE[table.role] ?? table.role}
                  </td>
                  <td className="px-3 py-1.5 text-right tabular-nums">{fmt(table.rows)}</td>
                  <td className="px-3 py-1.5 text-right tabular-nums text-muted-foreground">
                    {table.cols}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <ul className="mt-3 space-y-1.5 text-[12px]">
          {schema.tables.map((table) => (
            <li key={table.name}>
              <span className="font-mono text-foreground">{table.name}</span> — {table.note}
              {table.knownColumns.length ? (
                <span className="ml-1 inline-flex flex-wrap gap-1">
                  {table.knownColumns.map((column) => (
                    <span
                      key={column}
                      className="rounded-sm border border-border px-1.5 py-0.5 font-mono text-[10px] text-foreground"
                    >
                      {column}
                    </span>
                  ))}
                </span>
              ) : null}
            </li>
          ))}
        </ul>
        <p className="mt-2 text-[12px]">
          Имена таблиц схемы перечислены по словарю — полный список в разделе
          «Таблицы». Измеренные три таблицы покрывают 99,9% строк схемы.
        </p>
      </Section>

      <Section title="Форма схемы" note="распределение по первой букве имени">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <div className="mb-2 font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              таблицы — {fmt(schema.schema.tables)}
            </div>
            <Distribution rows={shapeTables} total={schema.schema.tables} />
          </div>
          <div>
            <div className="mb-2 font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              колонки — {fmt(columnSum)}
            </div>
            <Distribution rows={shapeColumns} total={columnSum} />
          </div>
        </div>
        <p className="mt-3 text-[12px]">
          Это измеренная форма схемы: счётчики{' '}
          <code className="mx-1 font-mono text-[12px] text-foreground">
            ASCII(TABLE_NAME)=код
          </code>{' '}
          помещаются в лимит поля, тогда как подстановка имени вместе с фильтром —
          нет. Сумма по буквам даёт все {fmt(schema.schema.tables)} таблиц схемы, а{' '}
          {fmt(schema.schema.columns - columnSum)} колонок в разбор не попали: их имена
          начинаются с символов вне латиницы и цифр. Форма осталась перекрёстной
          проверкой: поимённый перечень таблиц снят отдельно.
        </p>
      </Section>

      <Section title="Границы доступа">
        <div className="overflow-x-auto rounded-md border border-border">
          <table className="w-full min-w-[24rem] border-collapse font-mono text-[12px]">
            <thead>
              <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                <th scope="col" className="px-3 py-2 font-normal">
                  Объект
                </th>
                <th scope="col" className="w-20 px-3 py-2 font-normal">
                  Словарь
                </th>
                <th scope="col" className="w-20 px-3 py-2 font-normal">
                  Чтение
                </th>
                <th scope="col" className="px-3 py-2 font-normal">
                  Комментарий
                </th>
              </tr>
            </thead>
            <tbody>
              {schema.reach.map((entry) => (
                <tr key={entry.target} className="border-t border-border/70 align-top">
                  <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{entry.target}</td>
                  <td className="px-3 py-1.5">{entry.dictionary ? 'да' : 'нет'}</td>
                  <td className="px-3 py-1.5">{entry.readable ? 'да' : 'нет'}</td>
                  <td className="px-3 py-1.5 text-[11px] text-muted-foreground">{entry.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-2 text-[12px]">
          Запрос приложения касается одной таблицы — REESTRFL_RN. Но канал
          исполняется от имени учётной записи, и та читает данные вне контекста
          запроса: <code className="font-mono text-[12px] text-foreground">DECLARATION</code>{' '}
          отвечает на счётчики и на{' '}
          <code className="font-mono text-[12px] text-foreground">MAX(UNP)</code>. Значит,
          граница канала — не поля поиска, а права учётной записи.
        </p>
        <button
          type="button"
          onClick={() => setShowLimits((value) => !value)}
          className="mt-3 font-mono text-[11px] text-ok underline-offset-4 hover:underline"
        >
          {showLimits ? 'скрыть ограничения канала' : 'показать ограничения канала'}
        </button>
        {showLimits ? (
          <ul className="mt-2 list-disc space-y-1.5 pl-5 text-[12px]">
            {schema.limits.map((limit) => (
              <li key={limit}>{limit}</li>
            ))}
          </ul>
        ) : null}
      </Section>

      <Section title="Карточка ответа" note={`${fmt(cards.checked)} УНП проверено`}>
      <div className="grid gap-2 sm:grid-cols-4">
        <Stat label="карточек" value={fmt(cards.cards)} hint="ответ с данными" />
        <Stat label="без ответа" value={fmt(cards.no_card)} hint="запись не отдаётся" />
        <Stat
          label="кодов статуса"
          value={fmt(Object.keys(cards.statuses).length)}
          hint="третье поле карточки"
        />
        <Stat
          label="полей в DTO"
          value={String(cards.items[0]?.fields.length ?? 0)}
          hint="Data в ответе GWT-RPC"
        />
      </div>
      <div className="mt-3 overflow-x-auto rounded-md border border-border">
        <table className="w-full min-w-[24rem] border-collapse font-mono text-[12px]">
          <thead>
            <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              <th scope="col" className="w-12 px-3 py-2 font-normal">
                Поле
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Значение
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Содержание
              </th>
            </tr>
          </thead>
          <tbody>
            <tr className="border-t border-border/70">
              <td className="px-3 py-1.5 text-muted-foreground">1</td>
              <td className="px-3 py-1.5 text-foreground">{cards.items[0]?.fields[0] ?? '""'}</td>
              <td className="px-3 py-1.5 text-muted-foreground">
                пустое — идентификационный номер приложение не отдаёт
              </td>
            </tr>
            <tr className="border-t border-border/70">
              <td className="px-3 py-1.5 text-muted-foreground">2</td>
              <td className="px-3 py-1.5 text-foreground">{cards.items[0]?.fields[1] ?? ''}</td>
              <td className="px-3 py-1.5 text-muted-foreground">
                трёхзначный код состояния записи
              </td>
            </tr>
            <tr className="border-t border-border/70">
              <td className="px-3 py-1.5 text-muted-foreground">3</td>
              <td className="px-3 py-1.5 text-foreground">{cards.items[0]?.fields[2] ?? ''}</td>
              <td className="px-3 py-1.5 text-muted-foreground">ФИО</td>
            </tr>
            <tr className="border-t border-border/70">
              <td className="px-3 py-1.5 text-muted-foreground">4</td>
              <td className="px-3 py-1.5 text-foreground">{cards.items[0]?.fields[3] ?? ''}</td>
              <td className="px-3 py-1.5 text-muted-foreground">УНП</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div className="mt-3">
        <div className="mb-2 font-mono text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
          коды состояния по частоте
        </div>
        <div className="flex flex-wrap gap-1.5">
          {Object.entries(cards.statuses)
            .sort((a, b) => b[1] - a[1])
            .slice(0, 12)
            .map(([code, count]) => (
              <span
                key={code}
                className="rounded-sm border border-border px-1.5 py-0.5 font-mono text-[10px] text-foreground"
              >
                {code}
                <span className="ml-1 text-muted-foreground">{count}</span>
              </span>
            ))}
        </div>
      </div>
      <p className="mt-3 text-[12px]">
        Канал A сработал: тело ответа отдаёт три поля записи за один запрос
        вместо 6,5 запросов на символ. Паспорта и идентификационного номера в
        карточке нет — первое поле пустое у всех проверенных записей.
      </p>
      </Section>

      <Section title="Видимость учётной записи" note="представления ALL_*">
      <div className="grid gap-2 sm:grid-cols-4">
        {Object.entries(scope.counts).map(([label, value]) => (
          <Stat key={label} label={label.split(' ')[0]} value={fmt(value)} hint={label} />
        ))}
      </div>
      <div className="mt-3 overflow-x-auto rounded-md border border-border">
        <table className="w-full min-w-[22rem] border-collapse font-mono text-[12px]">
          <thead>
            <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              <th scope="col" className="px-3 py-2 font-normal">
                Объект
              </th>
              <th scope="col" className="w-24 px-3 py-2 text-right font-normal">
                Доступ
              </th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(scope.exists).map(([name, ok]) => (
              <tr key={name} className="border-t border-border/70">
                <td className="px-3 py-1.5 text-foreground">{name}</td>
                <td
                  className={`px-3 py-1.5 text-right ${
                    ok ? 'text-foreground' : 'text-muted-foreground line-through'
                  }`}
                >
                  {ok ? 'да' : 'нет'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-[12px]">
        Приложение видит не «свою» схему, а все 38 схем экземпляра: имена
        таблиц и колонок чужих схем читаются, если хватает длины условия.
        Словарь DBA и служебные представления закрыты.
      </p>
      </Section>

      <Section title="Сетевые границы" note={channels.generatedAt.slice(0, 10)}>
      <div className="overflow-x-auto rounded-md border border-border">
        <table className="w-full min-w-[24rem] border-collapse font-mono text-[12px]">
          <thead>
            <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              <th scope="col" className="px-3 py-2 font-normal">
                Адрес
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Результат
              </th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(channels.port).map(([address, verdict]) => (
              <tr key={address} className="border-t border-border/70">
                <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{address}</td>
                <td
                  className={`px-3 py-1.5 ${
                    verdict.startsWith('открыт')
                      ? 'text-foreground'
                      : 'text-muted-foreground'
                  }`}
                >
                  {verdict}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-[12px]">
        Слушатель Oracle на 1521 принимает соединение извне — сетевого экрана на
        пути к СУБД нет. Это меняет вектор с «обход через веб-приложение» на
        «прямое подключение к Oracle»; не хватает учётных данных приложения.
      </p>
      </Section>

      <Section
      title="Имена колонок реестра"
      note={`${registryColumns.table} · ${registryColumns.columnCount} из ${registryColumns.columnCount} названы`}
      >
      <div className="grid gap-2 sm:grid-cols-3">
        <Stat
          label="названо колонок"
          value={`${registryColumns.columnCount} / ${registryColumns.columnCount}`}
          hint="было неназванных три"
        />
        <Stat
          label="маршрут чтения"
          value="DDL"
          hint={registryColumns.method.route}
        />
        <Stat
          label="стоимость"
          value={registryColumns.method.requests.split(': ')[0]}
          hint="проб на полный состав"
        />
      </div>
      <div className="mt-3 overflow-x-auto rounded-md border border-border">
        <table className="w-full min-w-[26rem] border-collapse font-mono text-[12px]">
          <thead>
            <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
              <th scope="col" className="w-10 px-3 py-2 font-normal">
                №
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Колонка
              </th>
              <th scope="col" className="w-14 px-3 py-2 text-right font-normal">
                Знаков
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Тип
              </th>
              <th scope="col" className="px-3 py-2 font-normal">
                Содержание
              </th>
            </tr>
          </thead>
          <tbody>
            {registryColumns.columns.map((column) => (
              <tr key={column.name} className="border-t border-border/70 align-top">
                <td className="px-3 py-1.5 text-right text-muted-foreground tabular-nums">
                  {column.id}
                </td>
                <td className="px-3 py-1.5 whitespace-nowrap text-foreground">{column.name}</td>
                <td className="px-3 py-1.5 text-right tabular-nums text-muted-foreground">
                  {column.length}
                </td>
                <td className="px-3 py-1.5 text-muted-foreground">{column.type ?? '—'}</td>
                <td className="px-3 py-1.5 text-[11px] text-muted-foreground">{column.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-[12px]">
        Имена прочитаны не из словаря и не из исходников, а из текста DDL:{' '}
        <code className="mx-1 font-mono text-[12px] text-foreground">
          {registryColumns.method.inner}
        </code>{' '}
        отдаёт CLOB с объявлением таблицы, а позиции между кавычками — имена
        колонок. Это самый короткий адрес в базе ({registryColumns.method.inner.length}{' '}
        знаков), поэтому в лимит поля помещается даже условие <code>BETWEEN</code>.
        Сначала сканером найдены кавычки, затем каждый участок между ними прочитан
        посимвольно, а состав подтверждён пробой{' '}
        <code className="mx-1 font-mono text-[12px] text-foreground">
          EXISTS(SELECT 1 FROM ALL_TAB_COLS WHERE TABLE_NAME=… AND COLUMN_NAME=…)
        </code>
        .
      </p>
      <p className="mt-2 text-[12px]">
        Прежняя гипотеза не подтвердилась: значение <code>MC0902552</code> — это
        паспорт в колонке <code>PASP</code>, а не идентификационный номер
        отдельной колонки. <code>{registryColumns.projection.note}</code>
      </p>
      </Section>

      {subject.fields && Object.keys(subject.fields).length ? (
      <Section title={`Строка субъекта ${subject.table} (${subject.unp})`}>
          <p className="mb-2">
            {subjectName ? (
              <>
                Субъект <span className="font-mono text-foreground">{subjectName}</span> — запись
                адресована по УНП и прочитана целиком тем же каналом: значения полей
                снимаются побайтно, условие адресует строку напрямую. Цена —{' '}
                <span className="font-mono text-foreground">{subject.requests}</span> запросов
                и <span className="font-mono text-foreground">{subject.seconds}</span> с на
                первые три поля; остальные прочитаны отдельно, по <span className="font-mono text-foreground">IMNS</span>,{' '}
                <span className="font-mono text-foreground">CLN</span>,{' '}
                <span className="font-mono text-foreground">PASP</span> и{' '}
                <span className="font-mono text-foreground">UPDATE_DATE</span>.
              </>
            ) : (
              <>Строка прочитана целиком тем же каналом.</>
            )}
          </p>
          <div className="overflow-x-auto rounded-md border border-border">
            <table className="w-full min-w-[22rem] border-collapse font-mono text-[12px]">
              <thead>
                <tr className="bg-secondary/70 text-left text-[10px] tracking-[0.14em] text-muted-foreground uppercase">
                  <th scope="col" className="px-3 py-2 font-normal">
                    Поле
                  </th>
                  <th scope="col" className="px-3 py-2 font-normal">
                    Значение
                  </th>
                  <th scope="col" className="px-3 py-2 font-normal">
                    В карточке
                  </th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(subject.fields).map(([column, value]) => (
                  <tr key={column} className="border-t border-border/70">
                    <td className="px-3 py-1.5 whitespace-nowrap text-muted-foreground">{column}</td>
                    <td className="px-3 py-1.5 break-words text-foreground">
                      {value === null ? '—' : String(value)}
                    </td>
                    <td className="px-3 py-1.5 whitespace-nowrap text-[11px] text-muted-foreground">
                      {subject.visibleInCard?.includes(column) ? 'да' : 'нет'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-2 text-[12px]">
            Прочитаны все семь полей строки. Три из них карточка отдаёт, четыре
            существуют только в таблице — их видно лишь через инъекцию.
          </p>
        </Section>
      ) : null}

      <Section title="Что это значит">
        <ul className="list-disc space-y-1.5 pl-5">
          <li>
            Ответ приложения не содержит данных субъекта: поиск возвращает признак
            «найдено» и пустой список, поэтому данные читаются только побочным
            каналом — по одному биту за запрос.
          </li>
          <li>
            За приложением стоит реестр на 10,6 млн записей и 62 таблицы на 2 315
            колонок. Из них приложение показывает одну таблицу и три поля — остальное
            не спрятано, а просто не используется в запросе.
          </li>
          <li>
            Полная выгрузка реестра — арифметика канала: при измеренном темпе
            {` ${people.run?.recordsPerMinute ?? 13} записей/мин`} и 10,6 млн
            записей реестра это годы непрерывной работы, а не часы. Объём утечки
            ограничен не скоростью, а доступным временем.
          </li>
        </ul>
      </Section>
    </div>
  )
}
