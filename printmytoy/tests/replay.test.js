import test from 'node:test'
import assert from 'node:assert/strict'
import { withCheckedReplay } from '../src/replay.ts'
test('A stalled preview can finish from the checked-only copy of its exact recipe', async (t) => {
  const live = Promise.withResolvers()
  t.mock.method(globalThis, 'fetch', async (path, init) => {
    assert.equal(path, '/live/armor?checked=1')
    assert.equal(init.body, 'recipe')
    return new Response('checked', { headers: { 'X-Geometry-Cache': 'hit' } })
  })
  assert.equal(
    await withCheckedReplay(
      'recipe',
      undefined,
      () => live.promise,
      (r) => r.text(),
      1
    ),
    'checked'
  )
  live.resolve('late')
})
test('No fallback on a fast live result or rejection', async (t) => {
  const mock = t.mock.method(globalThis, 'fetch', async () => new Response())
  assert.equal(
    await withCheckedReplay(
      'recipe',
      undefined,
      async () => 'live',
      (r) => r.text(),
      1
    ),
    'live'
  )
  await assert.rejects(
    withCheckedReplay(
      'recipe',
      undefined,
      async () => {
        throw Error('fit')
      },
      (r) => r.text(),
      1
    ),
    /fit/
  )
  await new Promise((done) => setTimeout(done, 10))
  assert.equal(mock.mock.callCount(), 0)
})
test('Missing or broken cached copies cannot override a live check', async (t) => {
  for (const response of [
    new Response(null, { status: 204 }),
    new Response('bad', { headers: { 'X-Geometry-Cache': 'hit' } }),
  ]) {
    const started = Promise.withResolvers()
    const mock = t.mock.method(globalThis, 'fetch', async () => {
      started.resolve()
      return response
    })
    const job = withCheckedReplay(
      'recipe',
      undefined,
      async () => {
        await started.promise
        return 'live'
      },
      (r) => r.json(),
      1
    )
    assert.equal(await job, 'live')
    mock.mock.restore()
  }
})
