import { test } from 'node:test'
import assert from 'node:assert/strict'
import { posthog } from 'posthog-js/dist/module.slim.no-external.js'
import { analytics } from '../src/analytics.ts'

test('Development and preview hosts never initialize PostHog', async (t) => {
  const init = t.mock.method(posthog, 'init', () => {})
  for (const url of [
    'http://127.0.0.1:8797/',
    'https://preview.workers.dev/',
    'https://printmytoy.app.example/',
  ]) {
    globalThis.location = new URL(url)
    await analytics(true)('$pageview', 'maintenance')
  }
  globalThis.location = new URL('https://printmytoy.app/')
  await analytics(false)('$pageview', 'prism')
  assert.equal(init.mock.callCount(), 0)
})

test('Print Now keeps the initiating URL and records the guide as a separate page', async (t) => {
  const init = t.mock.method(posthog, 'init', () => {})
  const capture = t.mock.method(posthog, 'capture', () => {})
  const home = 'https://printmytoy.app/?robot=prism&utm_source=timeline'
  const guide = 'https://printmytoy.app/print?robot=prism&format=stl'
  globalThis.location = new URL(home)
  const track = analytics(true)
  const clicked = track('print_requested', 'prism', { format: 'stl' })
  location.href = guide
  await Promise.all([
    clicked,
    track('$pageview', 'prism'),
    track('download_requested', 'prism', { format: 'stl', scope: 'full', source: 'automatic' }),
  ])
  assert.equal(init.mock.callCount(), 1)
  const [key, config] = init.mock.calls[0].arguments
  assert.match(key, /^phc_/)
  assert.equal(config.api_host, 'https://us.i.posthog.com')
  assert.equal(config.capture_pageview, false)
  assert.equal(config.before_send, undefined)
  assert.deepEqual(
    capture.mock.calls.map(({ arguments: [event, properties] }) => [
      event,
      properties.$pathname,
      properties.$current_url,
    ]),
    [
      ['print_requested', '/', home],
      ['$pageview', '/print', guide],
      ['download_requested', '/print', guide],
    ]
  )
})

test('An unavailable analytics client does not interrupt the app', async (t) => {
  globalThis.location = new URL('https://www.printmytoy.app/customize')
  const init = t.mock.method(posthog, 'init', () => {
    throw Error('blocked')
  })
  const capture = t.mock.method(posthog, 'capture', () => {})
  await analytics(true)('design_updated', 'prism', { source: 'agent' })
  assert.equal(init.mock.callCount(), 1)
  assert.equal(capture.mock.callCount(), 0)
})
