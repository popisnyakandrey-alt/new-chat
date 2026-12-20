import findpersonRaw from '@/data/grp/findperson.json'
import matrixRaw from '@/data/grp/matrix.json'
import bodiesRaw from '@/data/grp/probe_bodies.json'
import peopleRaw from '@/data/grp/people.json'
import speedRaw from '@/data/grp/speed.json'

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

export type GrpPersonRow = {
  unp: string
  full_name: string
  at: string
}

export type GrpRunStats = {
  generatedAt: string
  seconds: number
  records: number
  requests: number
  searchRequests: number
  readRequests: number
  searches: number
  requestsPerRecord: number
  searchPerRecord: number
  readPerRecord: number
  requestsPerSecond: number
  latencySeconds: number
  concurrency: number
  recordsPerMinute: number
  config: {
    workers: number
    readers: number
    chains: number
    rate: number
    finderShare: number
  }
}

export type GrpPeopleDoc = {
  generatedAt: string
  source: string
  total: number
  complete: boolean
  lengthMin: number
  lengthMax: number
  lengthAvg: number
  uniqueUnp: number
  commonParts: Array<{ name: string; count: number }>
  rows: GrpPersonRow[]
  run: Partial<GrpRunStats>
}

export type GrpSpeedDoc = {
  generatedAt: string
  title: string
  channel: {
    summary: string
    probes: Array<{ case: string; status: number; bytes: number; verdict: string }>
  }
  capacity: {
    summary: string
    points: Array<{ workers: number; rps: number; p50: number }>
    plateau: number
  }
  stages: Array<{
    id: string
    name: string
    recordsPerMinute: number
    requestsPerRecord: number
    requestsPerSecond: number
    note: string
  }>
  budget: {
    search: { title: string; requests: number; detail: string }
    read: { title: string; requests: number; detail: string }
    floor: { title: string; requests: number; detail: string }
  }
  pipeline: {
    summary: string
    steps: Array<{ title: string; detail: string }>
    budgetSplit: { search: number; read: number }
  }
}

export const finding = findpersonRaw as GrpFinding
export const matrix = matrixRaw as MatrixDoc
export const probeBodies = bodiesRaw as ProbeBodiesDoc
export const people = peopleRaw as GrpPeopleDoc
export const speed = speedRaw as GrpSpeedDoc

export function matrixMismatches(rows: MatrixRow[]): MatrixRow[] {
  return rows.filter((row) => row.expected !== 'ошибка' && row.expected !== row.observed)
}
