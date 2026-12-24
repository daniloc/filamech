import { test } from 'node:test'
import assert from 'node:assert/strict'
import { dimension, limits, setLens } from '../src/limits.ts'
import { bounds } from '../src/shapes.ts'

test('Each outline slider starts in range and respects the printed dimension contract', () => {
  for (const [site, { fields, sections, gap }] of Object.entries(bounds)) {
    const heights = Object.keys(fields).filter((k) => k.endsWith('Height') && k !== 'visorHeight')
    for (const [key, [value, min, max]] of Object.entries(fields)) {
      const [lo, hi] = limits(site, {}, key)
      assert.equal(dimension(site, {}, key), value)
      assert.ok(min <= lo && lo <= value && value <= hi && hi <= max, site + '.' + key)
      if (sections && heights.includes(key)) {
        for (const endpoint of [lo, hi]) {
          const values = heights.map((k) => Math.round(10 * (k === key ? endpoint : fields[k][0])))
          assert.ok(values.slice(1).every((v, i) => v - values[i] >= gap * 10))
        }
      }
    }
  }
})

test('Visor shape, stroke, and vertical placement restrict one another', () => {
  const s = { dimensions: { visorWidth: 17.8, visorHeight: 3, visorOffset: -3.5, visorStroke: 3.2 } }
  setLens(s, 'Cross')
  assert.deepEqual(s.dimensions, { visorWidth: 16, visorHeight: 4.6, visorOffset: -3.3, visorStroke: 1.8 })
  assert.deepEqual(limits('head', s, 'visorHeight'), [4.6, 4.6])
  assert.deepEqual(limits('head', s, 'visorStroke'), [1.2, 1.8])
  s.dimensions.visorOffset = 0
  s.dimensions.visorHeight = 8.1
  assert.deepEqual(limits('head', s, 'visorOffset'), [-1.5, 1.5])
  s.dimensions.visorStroke = 3.1
  assert.deepEqual(limits('head', s, 'visorHeight'), [7.8, 9])
  setLens(s, 'Capsule')
  assert.deepEqual(limits('head', s, 'visorWidth'), [9, 19.2])
  assert.deepEqual(limits('head', s, 'visorHeight'), [1.4, 9])
})

test('Wrist width and roundness stay within the rectangular core envelope', () => {
  for (let r = 0; r <= 100; r++) {
    const [width] = limits('forearm', { roundness: r }, 'wristWidth')
    assert.equal(width, Math.round(120 + (14 * Math.max(0, r - 75)) / 25) / 10)
    const dimensions = { wristWidth: width, wristDepth: width, middleWidth: 14, middleDepth: 14 }
    const [, high] = limits('forearm', { dimensions }, 'roundness')
    assert.ok(high >= r)
    if (high < 100) assert.ok(limits('forearm', { roundness: high + 1 }, 'wristWidth')[0] > width)
  }
  assert.deepEqual(limits('forearm', { dimensions: { middleHeight: 8 } }, 'wristHeight'), [0, 4.4])
})

test('Only explicitly adjusted rear dimensions stop following the front', () => {
  const s = { dimensions: { ankleWidth: 18, ankleDepth: 17 }, calf: { ankleWidth: 20 } }
  assert.equal(dimension('shin', s, 'ankleWidth', true), 20)
  assert.equal(dimension('shin', s, 'ankleDepth', true), 17)
  delete s.calf.ankleWidth
  assert.equal(dimension('shin', s, 'ankleWidth', true), 18)
})
