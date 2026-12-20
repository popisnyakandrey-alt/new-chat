import findpersonRaw from '@/data/grp/findperson.json'
import matrixRaw from '@/data/grp/matrix.json'
import bodiesRaw from '@/data/grp/probe_bodies.json'

export type GrpVector = {
  dto: string
  fieldPosition: string
  field: string
  safeField: string
  template: string
  headers: string[]
  frame: string
}

export type GrpOracle = {
  true: { marker: string; bytes: number; seconds: string }
  false: { marker: string; bytes: number; seconds: string }
  note: string
}

export type GrpPayload = {
  limitBytes: number
  limitNote: string
  rule: string
  precedence: string
  works: string[]
  blocked: string[]
  masking?: string
}

export type GrpDatabase = {
  engine: string
  engineEvidence: string
  schemaTables: number
  dictionaryReadable: boolean
  searchedColumn: string
  note: string
  tablesWithUnp?: number
  tablesWithFullName?: number
  searchedTable?: string
  searchedRows?: number
  searchedColumns?: number
  scopeColumns?: string
  scopeNote?: string
  rowsNote?: string
  sampledTables?: string[]
}

export type GrpContour = { path: string; note: string }

export type GrpFinding = {
  id: string
  host: string
  title: string
  severity: string
  endpoint: string
  protocol: string
  capturedAt: string
  auth: string
  summary: string
  vector: GrpVector
  oracle: GrpOracle
  payload: GrpPayload
  database: GrpDatabase
  contour: GrpContour[]
  impact: string[]
  fix: string[]
}

export type MatrixRow = {
  label: string
  payload: string
  expected: string
  observed: string
  seconds: number
  bytes: number
}

export type MatrixDoc = {
  generatedAt: string
  target: string
  method: string
  oracle: { true: string; false: string }
  rows: MatrixRow[]
}

export type ProbeBodyRow = {
  label: string
  payload: string
  payloadBytes: number
  status: number
  bytes: number
  seconds: number
  body: string
}

export type ProbeBodiesDoc = {
  generatedAt: string
  target: string
  rows: ProbeBodyRow[]
}

export const finding = findpersonRaw as GrpFinding
export const matrix = matrixRaw as MatrixDoc
export const probeBodies = bodiesRaw as ProbeBodiesDoc

export function matrixMismatches(rows: MatrixRow[]): MatrixRow[] {
  return rows.filter((row) => row.expected !== 'ошибка' && row.expected !== row.observed)
}
