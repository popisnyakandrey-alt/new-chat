'use client'

import { useMemo, useState } from 'react'
import { Contact, IdCard, ShieldAlert } from 'lucide-react'
import subjectRaw from '@/data/grp/person_full3.json'

type Dump = {
  unp: string
  fio: string
  generatedAt: string
  requests: number
  seconds: number
  registry: Record<string, string | null>
  declarations: Record<string, Record<string, string>>
}

const dump = subjectRaw as Dump

/** Человекочитаемые названия колонок декларации TNS04001. */
const FIELD_LABEL: Record<string, string> = {
  NNS04001: 'Номер декларации',
  NKUZ: 'Код учреждения',
  CLN: 'Ключ связи с реестром',
  VNAIMP: 'ФИО заявителя',
  DREG: 'Дата регистрации',
  CSTATUS: 'Статус записи',
  NDEL: 'Признак удаления',
  DOP: 'Дата операции',
  NPU00003: 'Код показателя',
  VPADRES: 'Адрес',
  CTPL: 'Тип плательщика',
  XMLADR: 'Адрес (XML)',
  XMLPASP: 'Паспорт (XML)',
  CUNPF: 'УНП в реестре',
  NMNS: 'Код МНС',
}

/** Поля с персональными данными — выделяются в карточке. */
const PERSONAL = new Set(['VNAIMP', 'VPADRES', 'XMLADR', 'XMLPASP', 'DREG', 'NNS04001'])

const REGISTRY_LABEL: Record<string, string> = {
  UNP: 'УНП',
  FULL_NAME: 'ФИО',
  STATE: 'Статус',
  PASP: 'Паспорт',
  CLN: 'Ключ связи',
  IMNS: 'Код МНС',
  UPDATE_DATE: 'Дата обновления',
}

/** Значения дочитываются побайтно; «?» — байт, который не удалось прочитать. */
function clean(value: string | null | undefined): string | null {
  if (value === null || value === undefined) return null
  if (value.startsWith('<время вышло') || value.startsWith('<ошибка')) return null
  return value.replace(/\?+$/, '')
}

function Row({
  label,
  value,
  accent,
}: {
  label: string
  value: string | null | undefined
  accent?: boolean
}) {
  value = clean(value)
  const empty = value === null || value === ''
  return (
    <div className="grid grid-cols-[minmax(8rem,14rem)_1fr] gap-3 border-t border-border/60 py-1.5 first:border-t-0">
      <dt className="font-mono text-[11px] tracking-[0.08em] text-muted-foreground uppercase">
        {label}
      </dt>
      <dd
        className={`font-mono text-[12px] break-words ${
          empty ? 'text-muted-foreground/50' : accent ? 'text-foreground' : 'text-foreground/90'
        }`}
      >
        {empty ? 'null' : value}
      </dd>
    </div>
  )
}

export function GrpPersonPanel() {
  const [showXml, setShowXml] = useState(false)
  const declaration = dump.declarations?.TNS04001 ?? {}
  const registry = dump.registry ?? {}

  const { personal, technical } = useMemo(() => {
    const entries = Object.entries(declaration).filter(([col]) => !col.startsWith('XML'))
    return {
      personal: entries.filter(([col]) => PERSONAL.has(col)),
      technical: entries.filter(([col]) => !PERSONAL.has(col)),
    }
  }, [declaration])

  const phone = declaration.VKONTAKT ?? null
  const xmlRows = entriesXml(declaration).filter(([, value]) => clean(value) !== null)

  return (
    <div className="flex flex-col gap-5">
      <header className="rounded-md border border-border bg-secondary/40 p-4">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="flex items-center gap-2 font-mono text-[13px] tracking-[0.1em] uppercase">
            <Contact className="h-4 w-4 text-critical" aria-hidden />
            Полная карточка субъекта
          </h3>
          <span className="font-mono text-[11px] text-muted-foreground">
            {dump.unp}
            {dump.requests ? ` · выгружено ${dump.requests} запросов за ${dump.seconds} с` : ''}
          </span>
        </div>
        <p className="mt-2 text-[13px] leading-relaxed text-foreground/90">
          {registry.FULL_NAME ?? dump.fio}
        </p>
      </header>

      <section className="rounded-md border border-border p-4">
        <h4 className="mb-2 flex items-center gap-2 font-mono text-[12px] tracking-[0.1em] text-muted-foreground uppercase">
          <IdCard className="h-3.5 w-3.5" aria-hidden />
          Реестр физических лиц — REESTRFL_RN
        </h4>
        <dl>
          {Object.entries(REGISTRY_LABEL).map(([col, label]) => (
            <Row
              key={col}
              label={label}
              value={registry[col]}
              accent={col === 'FULL_NAME' || col === 'PASP'}
            />
          ))}
        </dl>
      </section>

      <section className="rounded-md border border-border p-4">
        <h4 className="mb-2 font-mono text-[12px] tracking-[0.1em] text-muted-foreground uppercase">
          Декларация — TNS04001
        </h4>
        <dl>
          {personal.map(([col, value]) => (
            <Row key={col} label={FIELD_LABEL[col] ?? col} value={value} accent />
          ))}
          {technical.map(([col, value]) => (
            <Row key={col} label={FIELD_LABEL[col] ?? col} value={value} />
          ))}
        </dl>
      </section>

      <section className="rounded-md border border-border p-4">
        <h4 className="mb-2 font-mono text-[12px] tracking-[0.1em] text-muted-foreground uppercase">
          Телефон и XML
        </h4>
        <dl>
          <Row label="Телефон (VKONTAKT)" value={phone} />
        </dl>
        <p className="mt-2 flex items-start gap-2 font-mono text-[11px] leading-relaxed text-muted-foreground">
          <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warn" aria-hidden />
          <span>
            В строке декларации поле контакта пусто: телефон в базе не хранится. Адрес и
            паспорт продублированы в XML-полях той же строки. Проверены все 17 таблиц
            схемы с колонкой контакта (MNS04001 и копии, NRZ04001, NRZ04004, TNS04001,
            TNS04004 и архивы, TNS04011 и варианты, WNS04001) — строка субъекта есть
            только в TNS04001. Колонка e-mail есть лишь в DECLARATION, но у субъекта
            там строк нет.
          </span>
        </p>
        {xmlRows.length > 0 && (
          <div className="mt-3">
            <button
              type="button"
              onClick={() => setShowXml((v) => !v)}
              className="font-mono text-[11px] text-muted-foreground underline decoration-dotted underline-offset-4 hover:text-foreground"
            >
              {showXml ? 'скрыть XML-поля' : `показать XML-поля (${xmlRows.length})`}
            </button>
            {showXml && (
              <dl className="mt-2">
                {xmlRows.map(([col, value]) => (
                  <Row key={col} label={FIELD_LABEL[col] ?? col} value={value} />
                ))}
              </dl>
            )}
          </div>
        )}
      </section>

      <p className="font-mono text-[11px] leading-relaxed text-muted-foreground">
        Значения прочитаны слепым каналом по инъекции в параметр УНП: 1 бит на ответ,
        диапазонный поиск по коду символа (≈8 проб на байт). Строка реестра читается
        прямо из области видимости запроса приложения, декларация — скалярной
        подвыборкой с корреляцией CUNPF = UNP.
      </p>
    </div>
  )
}

function entriesXml(declaration: Record<string, string>): Array<[string, string]> {
  return Object.entries(declaration).filter(([col]) => col.startsWith('XML'))
}
