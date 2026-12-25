import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { inventory } from '../src/assets.ts'
import { change, examples, fresh } from '../src/design.ts'

const catalog = JSON.parse(readFileSync('public/kits/catalog.json'))
const robot = change(fresh(catalog.robots[0]), catalog, [
  { part: 'forearm', side: 'Left', shape: { dimensions: { wristWidth: 15.8 }, roundness: 25 } },
  { part: 'forearm', side: 'Right', tool: examples.cannon },
])

test('CAD starts alongside stock assets, and partial previews omit unfinished parts and covered hands', async (t) => {
  const stock = Promise.withResolvers()
  const cad = Promise.withResolvers()
  const initial = Promise.withResolvers()
  const requests = []
  t.mock.method(globalThis, 'fetch', async (path) => {
    requests.push(path)
    if (path === '/live/armor') return cad.promise
    await stock.promise
    return new Response(readFileSync('public' + path))
  })
  const job = inventory(
    robot,
    catalog,
    () => assert.fail('No complete preview yet'),
    undefined,
    undefined,
    initial.resolve
  )
  assert.ok(requests.includes('/live/armor'))
  assert.ok(requests.includes('/kits/maintenance/model.bin'))
  stock.resolve()
  const pieces = await initial.promise
  const visible = new Set(pieces.map((p) => p.slot))
  assert.ok(visible.has('chest') && visible.has('handL'))
  for (const key of ['forearmL', 'forearmR', 'handR']) assert.ok(!visible.has(key))
  assert.equal(pieces.checks, undefined)
  cad.resolve(
    new Response('{"error":"joint collision"}\n', { headers: { 'Content-Type': 'application/x-ndjson' } })
  )
  await assert.rejects(job, /joint collision/)
})
