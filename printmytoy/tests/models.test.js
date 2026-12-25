import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { change, examples, fresh } from '../src/design.ts'
import { models, modelCode, modelLink, sharedCode, fromCode, draftKey } from '../src/models.ts'
import { liveSlider, ruler } from '../src/slider.ts'
import { morph } from '../src/morph.ts'
import { bounds } from '../src/shapes.ts'
import { arrays, inventory } from '../src/assets.ts'

const catalog = JSON.parse(readFileSync('public/kits/catalog.json'))
const stock = fresh(catalog.robots[0])
const diver = change(JSON.parse(readFileSync('public/examples/breakwater.json')), catalog, [
  { part: 'forearm', side: 'Left', tool: { ...examples.cannon, plugColor: '#ed4200' } },
  { part: 'forearm', side: 'Right', tool: examples.wrench },
])
test('Share links open the checked recipe directly and omit unrelated URL state', () => {
  for (const d of [stock, diver]) {
    const url = new URL(modelLink(d, 'https://printmytoy.app/print?format=stl&example=breakwater#other'))
    assert.equal(url.origin, 'https://printmytoy.app')
    assert.equal(url.pathname, '/customize')
    assert.equal(url.search, '?robot=' + d.base)
    assert.equal(url.hash, '#design=' + modelCode(d))
    assert.deepEqual(fromCode(sharedCode(url), catalog), d)
    assert.deepEqual(fromCode(url.href, catalog), d)
    assert.throws(() => fromCode(url.href.slice(0, -7), catalog))
    url.pathname = '/print'
    assert.equal(sharedCode(url), null)
    assert.throws(() => fromCode(url.href, catalog))
  }
  assert.equal(sharedCode(new URL('https://printmytoy.app/customize?robot=prism')), null)
  assert.throws(() => fromCode('https://printmytoy.app/customize#design=', catalog))
})
test('Versioned robot codes round trip the armor, tools and palette and validate the imported recipe', () => {
  for (const design of [stock, diver]) {
    const code = modelCode(design)
    assert.match(code, /^PMT1\.[\w-]+$/)
    assert.equal(modelCode(design), code)
    assert.deepEqual(fromCode(code.slice(0, 30) + '\n' + code.slice(30), catalog), design)
    assert.throws(() => fromCode(code.slice(0, -8), catalog))
    const damaged = code.slice(0, -10) + (code.at(-10) === 'A' ? 'B' : 'A') + code.slice(-9)
    assert.throws(() => fromCode(damaged, catalog))
  }
  assert.throws(() => fromCode('PMT2.abc', catalog))
  assert.throws(() => fromCode('PMT1.' + 'a'.repeat(44001), catalog))
  assert.throws(() => fromCode(modelCode({ ...stock, base: 'unknown' }), catalog))
  assert.throws(() => fromCode(modelCode({ ...stock, checks: {} }), catalog))
})
test('Legacy migration, reopening, copies and edits in stale tabs preserve separate local models', () => {
  const map = new Map([[draftKey, JSON.stringify(stock)]])
  const store = {
    getItem: (k) => map.get(k) ?? null,
    setItem: (k, v) => map.set(k, v),
    removeItem: (k) => map.delete(k),
    get length() {
      return map.size
    },
    key: (i) => [...map.keys()][i],
  }
  const shelf = models(store, catalog)
  const draft = shelf.last()
  assert.deepEqual(draft.design, stock)
  assert.equal(shelf.last().id, draft.id)
  const edited = shelf.save(diver, 'Diver', draft)
  assert.equal(edited.id, draft.id)
  const branch = shelf.save(stock, 'Diver', draft)
  assert.equal(branch.name, 'Diver 2')
  assert.notEqual(branch.id, draft.id)
  const copy = shelf.save(diver, 'Diver copy')
  assert.equal(shelf.list().length, 3)
  assert.equal(models(store, catalog).last().id, copy.id)
  shelf.remove(copy.id)
  assert.equal(shelf.last(), undefined)
  assert.deepEqual(shelf.list().find((x) => x.id === edited.id).design, diver)
})
test('Slider input redraws immediately and runs one check on release, including held arrow keys', () => {
  const slider = { setPointerCapture() {} }
  let draws = 0,
    checks = 0
  liveSlider(
    slider,
    () => draws++,
    () => checks++
  )
  slider.onpointerdown({ isPrimary: true, button: 0, pointerId: 1 })
  for (let i = 0; i < 80; i++) {
    slider.oninput()
    slider.onchange()
  }
  assert.equal(draws, 80)
  assert.equal(checks, 0)
  slider.onlostpointercapture()
  slider.onchange()
  assert.equal(checks, 1)
  for (let i = 0; i < 5; i++) {
    slider.onkeydown({ key: 'ArrowRight' })
    slider.oninput()
    slider.onchange()
  }
  assert.equal(checks, 1)
  slider.onkeyup()
  slider.onblur()
  assert.equal(checks, 2)
})
test('Every outline site deforms preview vertices without changing the source or accumulating drift', async () => {
  globalThis.fetch = async (path) => new Response(readFileSync('public' + path))
  const parts = await inventory(stock, catalog)
  for (const [site, spec] of Object.entries(bounds)) {
    const pieces = parts.filter((p) => p.slot === site || p.slot === site + 'L')
    assert.ok(pieces.length, site)
    for (const [key, [v, min, max]] of Object.entries(spec.fields)) {
      let changed = false
      for (const p of pieces) {
        // Stock hands have no guard. Include the three added knuckle
        // stations from geometry.engine.knuckles when testing a custom hand.
        const raw = arrays(p.mesh).positions
        const positions =
            site === 'hand'
              ? new Float32Array([...raw, 3.75, -6, 11.7, 4.5, -8.4, 11.7, 3, -11.6, 11.7])
              : raw,
          src = positions.slice(),
          dest = src.slice()
        morph(site, p.key, {}, { dimensions: { [key]: max === v ? min : max } }, src, dest)
        assert.ok(dest.every(Number.isFinite), key)
        changed ||= dest.some((x, i) => x !== src[i])
        morph(site, p.key, {}, {}, src, dest)
        assert.deepEqual(src, positions)
        assert.deepEqual(dest, positions)
      }
      assert.ok(changed, site + '.' + key)
    }
  }
})

test('Share opens the selected robot, a guide without a download, or a portable editor copy', async () => {
  const { shareLink } = await import('../src/share.ts')
  const source = 'https://printmytoy.app/print?robot=maintenance&format=stl&example=demo#mcp'
  assert.equal(shareLink('home', 'prism', stock, source), 'https://printmytoy.app/?robot=prism')
  assert.equal(shareLink('guide', 'prism', stock, source), 'https://printmytoy.app/print?robot=prism')
  const link = shareLink('edit', diver.base, diver, source)
  assert.deepEqual(fromCode(link, catalog), diver)
  assert.equal(new URL(link).searchParams.get('design'), modelCode(diver))
  assert.equal(new URL(link).hash, '')
})

test('Open Graph cards cover all kits and only explicit shares request a custom render', async () => {
  const { cardForUrl, previewCode } = await import('../src/cards.ts')
  const { publicLink } = await import('../src/links.ts')
  const origin = 'https://printmytoy.app'
  const paths = [
    '/',
    ...catalog.robots.flatMap((r) => ['/', '/print', '/customize'].map((route) => route + '?robot=' + r.id)),
  ]
  const names = new Set()
  for (const path of paths) {
    const card = cardForUrl(new URL(path, origin))
    assert.equal(card.path, path)
    assert.match(card.image, /^\/cards\/[a-z-]+\.jpg$/)
    const jpg = readFileSync('public' + card.image)
    assert.equal(jpg.readUInt16BE(0), 0xffd8)
    assert.ok(jpg.length > 20000)
    names.add(card.image)
  }
  assert.equal(names.size, paths.length)
  assert.equal(cardForUrl(new URL('/?robot=unknown', origin)).key, 'filamech')
  assert.equal(cardForUrl(new URL('/print?robot=prism&format=3mf', origin)).path, '/print?robot=prism')
  for (const d of [stock, diver]) {
    const link = new URL(publicLink(d, origin))
    const { path, image } = cardForUrl(link)
    assert.equal(path, link.pathname + link.search)
    assert.deepEqual(fromCode(previewCode(new URL(image, origin)), catalog), d)
    const legacy = new URL(modelLink(d, origin))
    assert.equal(cardForUrl(legacy).key, d.base + '-editor')
    assert.deepEqual(fromCode(legacy.href, catalog), d)
  }
})

test('Rulers mark true endpoints and every printable step even with coupled limits', () => {
  const width = ruler(18, 24.7, 0.1)
  assert.equal(width.length, 68)
  assert.deepEqual(width.filter(Boolean), ['18', '20', '22', '24.7'])
  const offset = ruler(-3.2, 3.2, 0.1)
  assert.equal(offset[32], '0')
  assert.equal(offset.at(-1), '3.2')
  assert.deepEqual(ruler(0, 100, 1).filter(Boolean), ['0', '25', '50', '75', '100'])
  assert.deepEqual(ruler(4.6, 4.6, 0.1), ['4.6'])
})
