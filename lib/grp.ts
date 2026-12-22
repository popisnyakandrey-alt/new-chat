import findpersonRaw from '@/data/grp/findperson.json'
import matrixRaw from '@/data/grp/matrix.json'
import bodiesRaw from '@/data/grp/probe_bodies.json'
import peopleRaw from '@/data/grp/people.json'
import speedRaw from '@/data/grp/speed.json'
import inventoryRaw from '@/data/grp/inventory.json'
import subjectRaw from '@/data/grp/subject.json'
import schemaRaw from '@/data/grp/schema.json'
import shapeRaw from '@/data/grp/shape.json'
import cardsRaw from '@/data/grp/cards.json'
import scopeRaw from '@/data/grp/scope2.json'
import channelsRaw from '@/data/grp/channels.json'
import columnsRaw from '@/data/grp/column_candidates.json'
import appSearchRaw from '@/data/grp/app_search.json'
import sourceQueryRaw from '@/data/grp/source_query.json'
import registryColumnsRaw from '@/data/grp/registry_columns.json'
import privilegesRaw from '@/data/grp/privileges.json'
import schemaTablesRaw from '@/data/grp/schema_tables.json'
import schemaProfileRaw from '@/data/grp/schema_profile.json'
import schemaColumnsRaw from '@/data/grp/schema_columns.json'
import pgRestRaw from '@/data/grp/pg_rest.json'
import bulkRaw from '@/data/grp/bulk.json'
import chainRaw from '@/data/grp/access_chain.json'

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

export type GrpAppSearchRow = {
  case: string
  request?: string
  bytes: number
  verdict: string
}

export type GrpAppSearchDoc = {
  generatedAt: string
  title: string
  summary: string
  card: {
    title: string
    detail: string
    example: { unp: string; name: string; bytes: number; fields: string[] }
  }
  modes: { title: string; detail: string; rows: GrpAppSearchRow[] }
  pair: { title: string; detail: string; rows: GrpAppSearchRow[] }
  injection: { title: string; detail: string; rows: GrpAppSearchRow[] }
  errors: { title: string; detail: string; rows: GrpAppSearchRow[] }
  density: {
    title: string
    detail: string
    records: number
    clusters: number
    span: number
    blocks: Array<{ prefix: string; records: number; density: number }>
    window: number
  }
}

export type GrpInventoryTable = {
  rows?: number
  cols?: number
  columnNames?: string[]
}

export type GrpInventoryDoc = {
  generatedAt?: string
  tableTotal?: number
  tables: Record<string, GrpInventoryTable>
  tableOrder?: string[]
  scope?: Record<string, boolean>
}

export type GrpRestDoc = {
  id: string
  capturedAt: string
  host: string
  endpoint: string
  service: string
  severity: string
  summary: string
  request: {
    contentType: string
    body: string
    note: string
    fields: string[][]
  }
  oracle: {
    trueRows: number
    falseRows: number
    note: string
    channels: Array<{ name: string; cost: string; detail: string }>
  }
  database: {
    engine: string
    name: string
    tables?: number
    schemas?: string | null
    schemaCount: number
    keywordProbes: Record<string, number>
    provisional?: boolean
    note: string
  }
  evidence: Array<{ label: string; request: string; observed: string }>
  timing: string[][]
  dataset: {
    table: string
    rows: number
    fields: string[]
    fieldNotes: Record<string, string>
    filled: Record<string, number>
    individuals: number
    entities: number
    sample: Array<{
      vunp: number
      name: string
      kind: string
      dreg?: string | null
      vpadres?: string | null
      vmns: string
    }>
    note: string
  }
  limits: string[]
  unreachable: string[]
  method: string[]
  impact: string[]
  fix: string[]
}

export type GrpSubjectField = {
  column: string
  value: string | number | null
}

export type GrpSubjectDoc = {
  table: string
  unp: string
  name?: string
  fields: Record<string, string | number | null>
  aggregates?: Record<string, number>
  requests?: number
  seconds?: number
  elapsed?: number
  complete?: boolean
  visibleInCard?: string[]
  note?: string
}

export type GrpSchemaTable = {
  name: string
  role: string
  rows: number
  cols: number
  knownColumns: string[]
  note: string
}

export type GrpSchemaReach = {
  target: string
  dictionary: boolean
  readable: boolean
  note: string
}

export type GrpSchemaDoc = {
  generatedAt: string
  engine: string
  schema: { tables: number; columns: number; note: string }
  tables: GrpSchemaTable[]
  reach: GrpSchemaReach[]
  limits: string[]
  subject: {
    unp: string
    name: string
    table: string
    state: string
    requests: number
    seconds: number
    note: string
  }
}

export type GrpShapeRow = { symbol: string; count: number }

export type GrpShapeDoc = {
  generatedAt: string
  symbols: string[]
  distribution: { tables: GrpShapeRow[]; columns: GrpShapeRow[] }
  seconds: number
}

export type GrpCardItem = {
  unp: string
  full_name: string
  bytes: number
  fields: string[]
}

export type GrpCardsDoc = {
  checked: number
  cards: number
  no_card: number
  statuses: Record<string, number>
  items: GrpCardItem[]
}

export type GrpScopeDoc = {
  exists: Record<string, boolean>
  counts: Record<string, number>
}

export type GrpChannelsDoc = {
  generatedAt: string
  port: Record<string, string>
}

export type GrpColumnCandidatesDoc = {
  table: string
  checked: number
  lengths: number[]
  confirmed: string[]
}

export type GrpRegistryColumn = {
  id: number
  name: string
  span: [number, number]
  length: number
  type: string | null
  note: string
}

export type GrpRegistryColumnsDoc = {
  generatedAt: string
  table: string
  schema: string
  rows: number
  columnCount: number
  method: {
    route: string
    inner: string
    note: string
    steps: string[]
    requests: string
  }
  columns: GrpRegistryColumn[]
  previous: {
    named: string[]
    unnamed: number
    lengths: number[]
    note: string
  }
  projection: {
    card: string[]
    note: string
  }
}

export type GrpPrivilegesDoc = {
  generatedAt: string
  target: string
  session: {
    privileges: string[]
    rolesGranted: string[]
    rolesEnabled: string[]
    dbaEnabledInSession: boolean
    hasPrivileges: boolean
    hasSystemPrivileges: boolean
    hasRoleGrants: boolean
    hasSessionRoles: boolean
  }
  dictionary: Record<string, boolean>
  executeGranted: Record<string, boolean>
  objectsVisible: string[]
  checkedPrivileges: number
  note: string
}

export type GrpSourceRule = {
  claim: string
  detail: string
}

export type GrpChainDoc = {
  generatedAt: string
  target: string
  summary: string
  privileges: Array<{ name: string; granted: boolean; note: string }>
  roles: Array<{ name: string; granted: boolean; enabled: boolean; note: string }>
  dictionary: Array<{ name: string; readable: boolean; note: string }>
  escalation: Array<{ vector: string; state: string; detail: string }>
  export: {
    directoryPath: string | null
    directoryPathMax: string | null
    directoryName: string | null
    directoryNameMax: string | null
    logTable: string | null
    logTablesCount: number | null
    fileName: string
    rowsCount: number | null
    note: string
  }
  jdbc: {
    tokensFound: string[]
    tokensAbsent: string[]
    passwordLiterals: string
    passwordNote: string
    tablesCount: number | null
    tableNote: string
    sourceOwner: string | null
    sourceMarkerLines: number | null
    sourceMarkerNote: string
    sourceLines: Array<{
    line: number
    text: string
    length: number
    owner?: string
    name?: string
  }>
  }
  verdict: string
}

export type GrpSourceToken = {
  line: number
  found: string[]
  note: string
}

export type GrpSourceLine = {
  line: number
  text: string
  note: string
}

export type GrpSourcePosition = {
  token: string
  pos: number | null
  note: string
}

export type GrpSourceRow = {
  line: number
  object: string
  marker: string
  address: string
  positions: GrpSourcePosition[]
  text: string
  note: string
}

export type GrpSourceQueryDoc = {
  generatedAt: string
  target: string
  summary: string
  rules: GrpSourceRule[]
  scan: {
    selectLines: number
    identLines: number[]
    queryLines: number[]
    reestrflLines?: number[]
    scope: string
  }
  tokens: GrpSourceToken[]
  candidates: {
    checked: number
    probes: number
    seconds: number
    note: string
  }
  rows: GrpSourceRow[]
  lines: GrpSourceLine[]
}

export type GrpSchemaTablesDoc = {
  generatedAt: string
  count: number
  tables: string[]
}

export type GrpSchemaTableProfile = {
  columns: number | null
  rows: number | null
}

export type GrpSchemaProfileDoc = {
  generatedAt: string
  tables: Record<string, GrpSchemaTableProfile>
}

export type GrpSchemaColumnSet = {
  quotes?: number
  identifiers: string[]
  types?: Record<string, string>
}

export type GrpSchemaColumnsDoc = Record<string, GrpSchemaColumnSet>

export type GrpSchemaTableRow = {
  name: string
  columns: number | null
  rows: number | null
  identifiers: string[]
  types: Record<string, string>
}

export type GrpBulkDoc = {
  generatedAt: string
  title: string
  question: string
  verdict: string
  channels: Array<{ name: string; carries: string; why: string; bulk: boolean }>
  cardProof: {
    title: string
    detail: string
    rows: Array<{ case: string; bytes: number; verdict: string }>
    conclusion: string
  }
  arithmetic: {
    title: string
    rows: Array<{ case: string; value: string }>
    conclusion: string
  }
  credentialHunt: { title: string; done: string[]; next: string[]; tooling: string }
  ifNoPassword: {
    title: string
    rows: Array<{ case: string; gain: string; note: string }>
  }
}

export const finding = findpersonRaw as GrpFinding
export const matrix = matrixRaw as MatrixDoc
export const probeBodies = bodiesRaw as ProbeBodiesDoc
export const people = peopleRaw as GrpPeopleDoc
export const speed = speedRaw as GrpSpeedDoc
export const inventory = inventoryRaw as GrpInventoryDoc
export const subject = subjectRaw as GrpSubjectDoc
export const schema = schemaRaw as GrpSchemaDoc
export const shape = shapeRaw as GrpShapeDoc
export const cards = cardsRaw as GrpCardsDoc
export const scope = scopeRaw as GrpScopeDoc
export const channels = channelsRaw as GrpChannelsDoc
export const columnCandidates = columnsRaw as GrpColumnCandidatesDoc
export const registryColumns = registryColumnsRaw as GrpRegistryColumnsDoc
export const privileges = privilegesRaw as GrpPrivilegesDoc
export const appSearch = appSearchRaw as GrpAppSearchDoc
export const sourceQuery = sourceQueryRaw as GrpSourceQueryDoc
export const schemaTables = schemaTablesRaw as GrpSchemaTablesDoc
export const schemaProfile = schemaProfileRaw as GrpSchemaProfileDoc
export const schemaColumns = schemaColumnsRaw as GrpSchemaColumnsDoc
export const pgRest = pgRestRaw as GrpRestDoc
export const bulk = bulkRaw as GrpBulkDoc
export const chain = chainRaw as GrpChainDoc

export function schemaTableRows(): GrpSchemaTableRow[] {
  const profiles = schemaProfile.tables ?? {}
  const columnSets = schemaColumns ?? {}
  const names = new Set<string>([
    ...schemaTables.tables,
    ...Object.keys(profiles),
    ...Object.keys(columnSets),
  ])
  return [...names]
    .sort()
    .map((name) => {
      const profile = profiles[name]
      const columnSet = columnSets[name]
      return {
        name,
        columns: profile?.columns ?? null,
        rows: profile?.rows ?? null,
        identifiers: columnSet?.identifiers ?? [],
        types: columnSet?.types ?? {},
      }
    })
    .sort((a, b) => (b.rows ?? -1) - (a.rows ?? -1) || a.name.localeCompare(b.name))
}

export function inventoryRows(): Array<{
  name: string
  rows: number | null
  cols: number | null
  inScope: boolean
}> {
  return Object.entries(inventory.tables)
    .map(([name, entry]) => ({
      name,
      rows: entry.rows ?? null,
      cols: entry.cols ?? null,
      inScope: Boolean(inventory.scope?.[name]),
    }))
    .sort((a, b) => (b.rows ?? -1) - (a.rows ?? -1))
}

export function matrixMismatches(rows: MatrixRow[]): MatrixRow[] {
  return rows.filter((row) => row.expected !== 'ошибка' && row.expected !== row.observed)
}
