/**
 * Builds data/edoctor/people.json from the phase D extraction output.
 *
 *   node scripts/build-people.mjs
 *
 * The extraction writes one JSONL file per table (phaseD_<table>.jsonl), each
 * line holding one row window.  This folds those windows into a single
 * structure and reports how much of each table has been pulled so far, so the
 * app can show progress while the run is still going.
 */
import { readFileSync, writeFileSync, readdirSync, existsSync } from 'node:fs'
import { join } from 'node:path'

const DUMP = process.env.ED_DUMP ?? '/tmp/ed/data'
const OUT = join(process.cwd(), 'data', 'edoctor')

const PEOPLE_TABLES = [
  'ks_fe_users',
  'ks_be_users',
  'ks_be_groups',
  'ks_be_permissions',
  'ks_fe_groups',
  'ks_fe_permissions',
  'ks_fe_groups2permissions',
  'ks_fe_user_param_vars',
  'ks_spam',
  'ks_poll',
  'ks_poll_answer',
  'ks_poll_ip',
  'ks_client',
  'ks_be_sessions',
  'ks_fe_user_param_vals',
]

const LABELS = {
  ks_fe_users: 'Учётные записи пользователей',
  ks_be_users: 'Администраторы',
  ks_be_groups: 'Группы администраторов',
  ks_be_permissions: 'Права администраторов',
  ks_fe_groups: 'Группы пользователей',
  ks_fe_permissions: 'Права пользователей',
  ks_fe_groups2permissions: 'Связь групп и прав',
  ks_fe_user_param_vars: 'Поля пользователей',
  ks_spam: 'Спам-регистрации',
  ks_poll: 'Опросы',
  ks_poll_answer: 'Ответы на опросы',
  ks_poll_ip: 'IP голосовавших',
  ks_client: 'Клиенты — медицинские организации',
  ks_be_sessions: 'Сессии администраторов',
  ks_fe_user_param_vals: 'Значения полей пользователей',
}

/**
 * Splits the ks_fe_users accounts into living people and the clinics that
 * were registered as an account.  The two share one table, which is exactly
 * why "436 accounts" and "72 clients" are both true at the same time.
 */
const ORG_MARKERS = [
  'больниц', 'клиник', 'поликлиник', 'поликлин', 'диспансер', 'медсанчасть',
  'медцентр', 'медицинск', 'цгб', 'црб', 'цдк', 'бсмп', 'нсд', 'роддом',
  'госпитал', 'санатор', 'аптека', 'лаборатор', 'диагност', 'приют',
  'стоматолог', 'онколог', 'кардиолог', 'инфекцион', 'туберкулез',
  'психиатр', 'психолог', 'консультаци', 'школ', 'детск', 'интернат',
  'здравниц', 'реабилитац', 'учрежден', 'комплекс', 'объединен',
  'стационар', 'хирург', 'физиотерап', 'центр', 'поликлиника', 'медпункт',
  'больничный', 'служба', 'служб', 'санаторий', 'клиническ', 'фонд',
  'общежити', 'пансионат', 'санаторий',
]

const GENERIC_MAILBOX = /^(info|admin|administrator|reception|office|mail|secretar|user|support|help|zakaz|zayavka|contact|helpdesk|admin|buh|buhgal|office|med|medsestra|glav|glavvrach|priem|registr|welcome|test|user1|user2)@/i

/**
 * The columns of one table are not all stored in the same charset: the
 * `login` column of ks_fe_users holds UTF-8 bytes while `fio` holds cp1251.
 * The dump was decoded as cp1251 on the way out, so a UTF-8 value comes out
 * as mojibake ("Р’РћРљРћР”" instead of "ВОКОД").
 *
 * Only values that carry the signature of that artefact are touched: a
 * "Р" followed by one of the characters UTF-8 continuation bytes turn into
 * when read as cp1251.  Everything else is left exactly as the server sent
 * it, so genuine cp1251 text never gets reinterpreted.
 */
const MOJIBAKE = /\u0420[\u00a0-\u04ff\u2010-\u2030]/

// cp1251 is not a Latin-1 code page, so the bytes cannot be recovered with
// Buffer.from(v, 'latin1'): U+0420 would become 0x20 instead of 0xD0.  The
// reverse table is built from the decoder itself.
const CP1251_BYTES = new Map()
{
  const decoder = new TextDecoder('windows-1251')
  for (let b = 0; b < 256; b++) {
    const ch = decoder.decode(Uint8Array.of(b))
    if (!CP1251_BYTES.has(ch)) CP1251_BYTES.set(ch, b)
  }
}

function cp1251Bytes(v) {
  const out = Buffer.alloc(v.length)
  for (let i = 0; i < v.length; i++) {
    const b = CP1251_BYTES.get(v[i])
    out[i] = b === undefined ? 0x3f : b
  }
  return out
}

function decodeValue(v) {
  if (v === undefined || v === null || v === '') return v
  if (!MOJIBAKE.test(v)) return v
  const decoded = cp1251Bytes(v).toString('utf8')
  return decoded.includes('\uFFFD') ? v : decoded
}

function normalizeCharset(rows, columns) {
  for (const row of rows) {
    for (const column of columns) {
      if (typeof row[column] === 'string') row[column] = decodeValue(row[column])
    }
  }
}

/**
 * Looks like a human name: words with a capital letter ("Иванов"), initials
 * ("Н.Г", "MG"), or a ФИО typed in lower case ("павлюкевич максим
 * викторович").  A single lower-case latin word is not a name — that is how
 * the accounts of clinics name themselves ("ncgb", "edoctori").
 */
function looksLikeFio(tokens) {
  if (tokens.length === 0) return false
  const cleaned = tokens.map((t) => t.replace(/\./g, ''))
  const words = cleaned.filter(
    (t) => !(t.length <= 3 && t === t.toUpperCase() && /[А-ЯЁA-Z]/.test(t))
  )
  if (words.length === 0) return false
  const named = words.every(
    (w) =>
      /^[А-ЯЁ][а-яё-]+$/.test(w) ||
      /^[A-Z][a-z-]+$/.test(w) ||
      (/^[а-яё-]+$/.test(w) && tokens.length > 1) ||
      (/^[a-z-]+$/.test(w) && tokens.length > 1)
  )
  return named
}

function classify(row) {
  const fio = (row.fio ?? '').trim()
  const name = (row.name ?? '').trim()
  const email = (row.email ?? '').trim()
  const text = `${fio} ${name}`.toLowerCase()
  if (ORG_MARKERS.some((w) => text.includes(w))) return 'org'
  if (GENERIC_MAILBOX.test(email)) return 'org'
  const tokens = fio.split(/\s+/).filter(Boolean)
  if (looksLikeFio(tokens)) return 'person'
  if (!fio && !name) return 'empty'
  return 'unknown'
}

const schemaPath = join(DUMP, 'schema.json')
if (!existsSync(schemaPath)) {
  console.error('нет %s — сначала завершите Фазу B', schemaPath)
  process.exit(1)
}
const rawSchema = JSON.parse(readFileSync(schemaPath, 'utf8'))

const tables = {}
for (const table of PEOPLE_TABLES) {
  const meta = rawSchema[table]
  if (!meta) continue
  const file = join(DUMP, `phaseD_${table}.jsonl`)
  const byId = new Map()
  if (existsSync(file)) {
    for (const line of readFileSync(file, 'utf8').split('\n')) {
      if (!line.trim()) continue
      let rec
      try {
        rec = JSON.parse(line)
      } catch {
        continue
      }
      for (const row of rec.rows ?? []) {
        const key = row.id ?? JSON.stringify(row)
        if (!byId.has(key)) byId.set(key, row)
      }
    }
  }
  const rows = [...byId.values()].sort((a, b) => Number(a.id ?? 0) - Number(b.id ?? 0))
  const columns = [...meta.columns]
  normalizeCharset(rows, columns)
  if (table === 'ks_fe_users') {
    for (const row of rows) row.kind = classify(row)
    columns.unshift('kind')
  }
  tables[table] = {
    label: LABELS[table] ?? table,
    columns,
    total: meta.rows ?? 0,
    extracted: rows.length,
    complete: rows.length >= (meta.rows ?? 0) && rows.length > 0,
    rows,
  }
}

const out = {
  generatedAt: new Date().toISOString(),
  tables,
}
writeFileSync(join(OUT, 'people.json'), JSON.stringify(out))
const total = Object.values(tables).reduce((n, t) => n + t.extracted, 0)
const want = Object.values(tables).reduce((n, t) => n + t.total, 0)
console.log(
  `people.json: ${Object.keys(tables).length} таблиц, строк ${total}/${want}`
)
