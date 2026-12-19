import targetRaw from '@/data/edoctor/target.json'
import schemaRaw from '@/data/edoctor/schema.json'
import rowsRaw from '@/data/edoctor/rows.json'

export type Target = {
  host: string
  finding: string
  severity: string
  oracleTrue: number
  oracleFalse: number
  endpoint: string
  parameter: string
  handler: string
  database: string
  dbUser: string
  server: string
  php: string
  mysql: string
  tables: number
  capturedAt: string
}

export type TableSchema = {
  columns: string[]
  types: string[]
  rows: number | null
}

export type RowSet = Record<string, Record<string, string>>

export const target = targetRaw as Target
export const schema = schemaRaw as Record<string, TableSchema>
export const sampleRows = rowsRaw as Record<string, RowSet>

export function columnsOf(table: string): string[] {
  return schema[table]?.columns ?? []
}

export function typesOf(table: string): string[] {
  return schema[table]?.types ?? []
}

export function rowsOf(table: string): number | null {
  return schema[table]?.rows ?? null
}

export function tablesWithRows(): string[] {
  return Object.keys(schema).filter((t) => (schema[t]?.rows ?? 0) > 0)
}

export function tablesWithSamples(): string[] {
  return Object.keys(sampleRows).filter((t) => Object.keys(sampleRows[t] ?? {}).length > 0)
}
