import assert from 'node:assert/strict'
import { DatabaseSync } from 'node:sqlite'
import test from 'node:test'
import { CardCache, cardLifetime } from '../worker/card-cache.ts'

test('shared previews survive a cold start, expire on schedule and stay bounded', () => {
  const db = new DatabaseSync(':memory:')
  const sql = {
    exec(query, ...values) {
      const rows = db
        .prepare(query)
        .all(...values.map((v) => (v instanceof ArrayBuffer ? new Uint8Array(v) : v)))
      return { toArray: () => rows }
    },
  }
  const key = (i) => Uint8Array.of(i).buffer
  const cache = new CardCache(sql)
  for (let i = 0; i < 129; i++) cache.put(key(i), key(i + 1), i)
  const cold = new CardCache(sql)
  assert.equal(cold.get(key(0), 129), undefined)
  assert.deepEqual([...cold.get(key(1), 129).jpeg], [2])
  const day = cardLifetime * 1000
  assert.equal(cold.get(key(1), day + 1), undefined)
  assert.equal(cold.prune(day + 1), day + 2)
  assert.equal(cold.prune(day + 128), undefined)
  assert.equal(db.prepare('SELECT count(*) AS n FROM previews').get().n, 0)
  db.close()
})
