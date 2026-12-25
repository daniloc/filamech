import test from 'node:test'
import assert from 'node:assert/strict'
import { DatabaseSync } from 'node:sqlite'
import { GeometryCache } from '../worker/geometry-cache.ts'

const encode = (text) => new TextEncoder().encode(text)
const recipe = encode('{"forearmL":{"kit":"maintenance","shape":{"roundness":25}}}').buffer
const mesh = ['AAA=', 'AQE=']
const preview = JSON.stringify({ preview: 'forearmL', pieces: [{ key: 'sleeve', mesh }] }) + '\n'
const proof = { gap: 0.1, poses: 133 }
const last = { prints: { forearmL: [mesh] }, checks: { L: proof, R: proof } }
const complete = preview + JSON.stringify(last) + '\n'
const stream = (data) => new Response(data, { headers: { 'Content-Type': 'application/x-ndjson' } })

function setup(t) {
  const db = new DatabaseSync(':memory:')
  t.after(() => db.close())
  const jobs = []
  let alarm = null
  const ctx = {
    waitUntil(p) {
      jobs.push(p)
    },
    storage: {
      getAlarm: async () => alarm,
      setAlarm: async (n) => {
        alarm = n
      },
      sql: {
        exec(query, ...params) {
          const rows = db
            .prepare(query)
            .all(...params.map((p) => (p instanceof ArrayBuffer ? new Uint8Array(p) : p)))
          return { toArray: () => rows }
        },
      },
    },
  }
  return { ctx, db, cache: new GeometryCache(ctx), flush: () => Promise.all(jobs) }
}
test('The first visitor sees live previews. Other visitors reuse the complete checked bytes, even after eviction', async (t) => {
  const { cache, ctx, flush } = setup(t)
  let builds = 0
  const end = Promise.withResolvers()
  const run = async () => {
    builds++
    return stream(
      new ReadableStream({
        async start(c) {
          c.enqueue(encode(preview))
          await end.promise
          c.enqueue(encode(JSON.stringify(last) + '\n'))
          c.close()
        },
      })
    )
  }
  const first = await cache.serve('v1', recipe, run)
  const reader = first.body.getReader()
  assert.deepEqual((await reader.read()).value, encode(preview))
  const next = cache.serve('v1', recipe, run)
  await new Promise((resolve) => setTimeout(resolve, 10))
  assert.equal(builds, 1)
  end.resolve()
  await reader.cancel()
  const second = await next
  assert.equal(second.headers.get('X-Geometry-Cache'), 'hit')
  assert.equal(await second.text(), complete)
  await flush()
  const restarted = new GeometryCache(ctx)
  assert.equal(await (await restarted.serve('v1', recipe, run)).text(), complete)
  assert.equal(builds, 1)
  await restarted.serve('v2', recipe, run)
  await restarted.serve('v1', encode('other geometry').buffer, run)
  await flush()
  assert.equal(builds, 3)
})
test('Incomplete, rejected, mismatched, and oversized results never get replayed', async (t) => {
  const { cache, db, flush } = setup(t)
  for (const make of [
    () => new Response('busy', { status: 429 }),
    () => new Response(complete),
    () => stream(preview),
    () => stream(complete.trimEnd()),
    () => stream(preview + '{"error":"joint collision"}\n'),
    () => stream(preview + JSON.stringify({ ...last, checks: { L: proof } }) + '\n'),
    () => stream(preview + JSON.stringify({ ...last, prints: { forearmR: [mesh] } }) + '\n'),
    () => stream(preview + JSON.stringify({ ...last, prints: { forearmL: [] } }) + '\n'),
    () => stream(' '.repeat(7_500_001) + complete),
  ]) {
    const response = await cache.serve('v1', recipe, async () => make())
    assert.equal(response.headers.get('X-Geometry-Cache'), null)
    assert.equal(await response.text(), await make().text())
    await flush()
    assert.equal(db.prepare('SELECT count(*) AS n FROM geometry').get().n, 0)
  }
  await assert.rejects(
    cache.serve('v1', recipe, async () => {
      throw Error('offline')
    }),
    /offline/
  )
  assert.equal(await (await cache.serve('v1', recipe, async () => stream(complete))).text(), complete)
  await flush()
  assert.equal(db.prepare('SELECT count(*) AS n FROM geometry').get().n, 1)
})
test('Geometry storage is bounded, expires on reads and is pruned by the alarm', async (t) => {
  const { ctx, cache, db, flush } = setup(t)
  const run = async () => stream(complete)
  const start = Date.now()
  for (let i = 0; i < 65; i++) {
    await cache.serve('v1', Uint8Array.of(i).buffer, run)
    await flush()
  }
  assert.equal(db.prepare('SELECT count(*) AS n FROM geometry').get().n, 64)
  assert.equal(
    (await cache.serve('v1', Uint8Array.of(64).buffer, run)).headers.get('X-Geometry-Cache'),
    'hit'
  )
  const alarm = await ctx.storage.getAlarm()
  assert.ok(alarm >= start + 86400000 && alarm <= Date.now() + 86400000)
  db.exec('UPDATE geometry SET expires=0')
  assert.equal((await cache.serve('v1', Uint8Array.of(64).buffer, run)).headers.get('X-Geometry-Cache'), null)
  await flush()
  const next = cache.prune()
  assert.ok(next >= alarm)
  assert.equal(db.prepare('SELECT count(*) AS n FROM geometry').get().n, 1)
  assert.equal(cache.prune(next), undefined)
})

test('Unavailable cache storage does not interrupt a live build', async (t) => {
  const { ctx, cache } = setup(t)
  ctx.storage.sql.exec = () => {
    throw Error('storage unavailable')
  }
  const r = await cache.serve('v1', recipe, async () => stream(complete))
  assert.equal(await r.text(), complete)
})
