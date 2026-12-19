/**
 * Converts the raw extraction output in /tmp/ed/data into the shape the app
 * imports.  Run it whenever a phase finishes:
 *
 *   node scripts/build-data.mjs
 */
import { readFileSync, writeFileSync, readdirSync, existsSync, mkdirSync } from 'node:fs'
import { join } from 'node:path'

const DUMP = process.env.ED_DUMP ?? '/tmp/ed/data'
const OUT = join(process.cwd(), 'data', 'edoctor')
mkdirSync(OUT, { recursive: true })

const split = (value) =>
  typeof value === 'string' && value.length ? value.split(',').filter(Boolean) : []

const schemaPath = join(DUMP, 'schema.json')
if (!existsSync(schemaPath)) {
  console.error('нет %s — Фаза B ещё не завершена', schemaPath)
  process.exit(1)
}

const raw = JSON.parse(readFileSync(schemaPath, 'utf8'))
const schema = {}
for (const [table, entry] of Object.entries(raw)) {
  schema[table] = {
    columns: split(entry.columns),
    types: split(entry.types),
    rows: typeof entry.rows === 'number' ? entry.rows : null,
  }
}
writeFileSync(join(OUT, 'schema.json'), JSON.stringify(schema, null, 1))
console.log('schema.json: %d таблиц', Object.keys(schema).length)

const rows = {}
for (const file of readdirSync(DUMP)) {
  if (!file.startsWith('rows_') || !file.endsWith('.json')) continue
  const table = file.slice('rows_'.length, -'.json'.length)
  const body = JSON.parse(readFileSync(join(DUMP, file), 'utf8'))
  const clean = {}
  // A finished table is grouped by row index; a table still being extracted is
  // written flat as "<row>.<column>" — both shapes are accepted here.
  for (const [key, value] of Object.entries(body)) {
    const dot = key.indexOf('.')
    const index = dot === -1 ? key : key.slice(0, dot)
    const column = dot === -1 ? null : key.slice(dot + 1)
    if (typeof value === 'string' && value.startsWith('ERR')) continue
    if (column === null) {
      clean[index] = { ...(clean[index] ?? {}), ...value }
    } else {
      clean[index] = { ...(clean[index] ?? {}), [column]: value }
    }
  }
  const usable = Object.fromEntries(
    Object.entries(clean).filter(([, cells]) => Object.keys(cells).length)
  )
  if (Object.keys(usable).length) rows[table] = usable
}
writeFileSync(join(OUT, 'rows.json'), JSON.stringify(rows, null, 1))
console.log('rows.json: %d таблиц со строками', Object.keys(rows).length)
