// Check what will actually go to Cloudflare, including proof for the exact download bytes.
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { unzipSync, strFromU8 } from 'fflate'
import { zipName } from '../src/assembly.ts'
import { allParts } from '../src/print.ts'
import { confirmed, fresh, validate } from '../src/design.ts'
const production = process.argv.includes('--production')
const read = (name) => readFileSync('dist/kits/' + name)
const catalog = JSON.parse(read('catalog.json'))
const report = JSON.parse(read('slice-report.json'))
const times = JSON.parse(readFileSync('src/print-times.json'))
const pending = []
assert.equal(catalog.version, 1)
assert.equal(new Set(catalog.frame).size, 13)
assert.deepEqual(
  catalog.robots.map((r) => r.id).sort(),
  readdirSync('robots')
    .filter((n) => n.endsWith('.json'))
    .sort()
    .map((n) => n.slice(0, -5))
)
for (const r of catalog.robots) {
  assert.equal(r.number, catalog.robots.indexOf(r) + 1)
  const recipe = JSON.parse(readFileSync('robots/' + r.id + '.json'))
  for (const [key, value] of Object.entries(recipe)) assert.deepEqual(r[key], value, 'Rebuild ' + r.id)
  validate(fresh(r), catalog)
  for (const step of [1, 2, 3, 4, 'motion', 'parts', 'strip']) {
    const sheet = read(r.id + '/guide-' + step + '.svg').toString()
    assert.match(sheet, /data:image\/png;base64,/)
    assert.doesNotMatch(sheet.replace(/href="data:[^"]*"/g, ''), /NaN|Infinity/)
    assert.equal(sheet.includes('<animate '), step === 'motion')
  }
  assert.equal(report[r.files['3mf']]?.sockets, 8, 'Socket seam checks are missing')
  for (const side of ['left', 'right']) {
    const checks = r.checks[side]
    assert.ok(checks.gap > 0.05 && checks.poses >= 133, 'Incomplete motion or clearance checks for ' + r.id)
  }
  for (const ext of ['3mf', 'stl']) {
    const bytes = read(r.id + '/' + zipName(ext))
    const split = unzipSync(bytes)
    assert.deepEqual(JSON.parse(strFromU8(split['design.json'])), fresh(r))
    assert.match(strFromU8(split['Print guide.txt']), /PETG/)
    assert.ok(read(r.id + '/robot.' + ext).equals(split[allParts + '.' + ext]))
    assert.deepEqual([...r.plates[0].keys].sort(), [...catalog.frame].sort())
    for (const { name } of r.plates) assert.ok(split[name + '.' + ext]?.length > 84, 'Missing plate ' + name)
    const digest = createHash('sha256').update(bytes).digest('hex')
    assert.equal(r.files[ext], digest, 'Artifact changed')
    const proof = report[digest]
    assert.equal(proof.plates.length, r.plates.length)
    const usage = ({ seconds, grams }) => ({ seconds, grams })
    assert.deepEqual(
      times[digest],
      { alternative: usage(proof), plates: proof.plates.map(usage) },
      'Refresh estimates with npm run slice'
    )
    for (const plate of proof.plates) assert.ok(plate.seconds > 0 && plate.grams > 0)
    if (ext === '3mf') assert.equal(proof.plates[0].sockets, 8)
    const warning = report[digest]?.warning ?? ''
    assert.doesNotMatch(warning, /floating/i, r.name + ' ' + ext + ' · ' + warning)
    if (warning) console.warn(r.name, ext, warning)
    assert.ok(
      report[digest]?.seconds > 0 && report[digest]?.grams > 0,
      'Missing Bambu proof for ' + r.id + ' ' + ext
    )
  }
  if (!confirmed(r)) pending.push(r.name)
  console.log(
    r.name +
      ' r' +
      r.revision +
      ' · geometry and slices checked · ' +
      (confirmed(r) ? 'print tested' : 'modelled')
  )
}
if (production && pending.length)
  throw Error('Physical assembly confirmation pending for ' + pending.join(', ') + '. See README.md.')
