/**
 * Rebuilds data/edoctor/people.json while the phase D extraction is running,
 * so the app shows live progress instead of a frozen snapshot.
 *
 *   node scripts/watch-people.mjs
 */
import { spawn } from 'node:child_process'
import { watch } from 'node:fs'
import { join } from 'node:path'

const OUT = join(process.cwd(), 'data', 'edoctor')
const INTERVAL = 120_000

function build() {
  const child = spawn('node', [join(process.cwd(), 'scripts', 'build-people.mjs')], {
    stdio: 'inherit',
    env: process.env,
  })
  child.on('exit', (code) => {
    if (code !== 0) console.error('build-people завершился с кодом', code)
  })
}

build()
setInterval(build, INTERVAL)
watch(join(OUT, 'phaseD_ks_be_users.jsonl'), { persistent: true }, () => {})
