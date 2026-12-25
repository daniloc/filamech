import { sleeveEdits } from '../src/tools.ts'
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fresh, change, examples, covered, toolKeys, validate } from '../src/design.ts'
import {
  resize,
  insert,
  remove,
  slideSeam,
  thicken,
  flareCollar,
  ringFrames,
  resizeJet,
} from '../src/stack.ts'

const catalog = JSON.parse(readFileSync('public/kits/catalog.json'))
const diver = JSON.parse(readFileSync('public/examples/breakwater.json'))
const apply = (tool) => change(diver, catalog, [{ part: 'forearm', side: 'Right', tool }])

test('A tool stows only its own hand and a regular sleeve restores the custom hand', () => {
  const d = apply(examples.wrench)
  assert.ok(covered(d, 'handR'))
  assert.ok(!covered(d, 'handL'))
  assert.deepEqual(d.slots.forearmL, diver.slots.forearmL)
  assert.deepEqual(toolKeys(d.slots.forearmR.tool, 'forearmR'), [
    'ring_1_right',
    'ring_2_right',
    'ring_3_right',
    'ring_4_right',
    'cap_wrench_right',
  ])
  assert.throws(() => change(d, catalog, [{ part: 'hand', side: 'Right', kit: 'prism' }]))
  const restored = change(d, catalog, [{ part: 'forearm', side: 'Right', kit: 'prism' }])
  assert.ok(!covered(restored, 'handR'))
  assert.deepEqual(restored.slots.handR, diver.slots.handR)
  assert.equal(restored.slots.forearmR.tool, undefined)
})

test('Rebalance ring heights in tenths without moving the wrist', () => {
  const tool = structuredClone(examples.cannon)
  tool.rings = insert(tool)
  for (let count = 5; count >= 2; count--) {
    assert.equal(tool.rings.length, count)
    for (const [i] of tool.rings.entries()) {
      for (const n of [2, 2.1, 5, 8.9, 9, 19, 21.1, 26]) {
        tool.rings = resize(tool.rings, i, n)
        apply(tool)
      }
    }
    if (count > 2) tool.rings = remove(tool, count - 1)
  }
})
test('Invalid tool designs are rejected on edit and import', () => {
  const kit = fresh(catalog.robots[0])
  for (const edit of [
    { height: 18 },
    { height: 19.4 },
    { thickness: 1.5 },
    { thickness: 3.41 },
    { thickness: 3.5 },
    { profile: 'raw' },
    { color: 'red' },
  ]) {
    const tool = structuredClone(examples.wrench)
    Object.assign(tool.rings[0], edit)
    assert.throws(() => apply(tool))
    kit.slots.forearmL.tool = tool
    assert.throws(() => validate(kit, catalog))
  }
  assert.throws(() => change(diver, catalog, [{ part: 'hand', tool: examples.cannon }]))
  assert.throws(() =>
    change(diver, catalog, [{ part: 'forearm', tool: examples.cannon, shape: { roundness: 10 } }])
  )
})

test('Handle drags stay printable at either limit and previews meet at the fixed cap', () => {
  for (const tool of Object.values(examples)) {
    const original = structuredClone(tool)
    for (const [i] of tool.rings.entries()) {
      for (const delta of [-100, -0.16, 0.27, 100]) {
        const { rings: tall } = slideSeam(tool.rings, Math.min(i, tool.rings.length - 2), delta)
        const { rings: thick } = thicken(tall, i, delta)
        apply({ ...tool, rings: thick })
        const frames = ringFrames(thick)
        assert.ok(Math.abs(frames[0].top - 6.95) < 1e-6)
        const last = frames.at(-1)
        assert.ok(Math.abs(last.top - last.length + 35.05) < 1e-6)
        for (const [j, row] of thick.entries()) {
          if (i !== j) assert.deepEqual(row, tall[j])
          else
            assert.equal(
              row.thickness,
              Math.min(i ? 6.7 : 3.4, Math.max(1.6, Math.round((tool.rings[i].thickness + delta) * 10) / 10))
            )
        }
      }
    }
    assert.deepEqual(tool, original)
  }
})

test('A seam moves the shared boundary first and pushes a minimum-height neighbor along', () => {
  const before = examples.wrench.rings
  const heights = (index, delta) => slideSeam(before, index, delta).rings.map((row) => row.height)
  assert.deepEqual(heights(2, -1.4), [19.5, 2, 2.6, 3.9])
  assert.deepEqual(heights(1, 1.4), [19.5, 3.4, 2.6, 2.5])
  assert.deepEqual(heights(0, 1.4), [20.9, 2, 2.6, 2.5])
  assert.deepEqual(heights(1, -10), [19, 2, 5, 2])
  assert.deepEqual(heights(0, 10), [22, 2, 2, 2])
  assert.deepEqual(heights(2, 0), [19.5, 2, 4, 2.5])
})

test('A blocked seam borrows from the other side before stopping', () => {
  const rows = examples.wrench.rings
  const grow = slideSeam(rows, 2, 1.3)
  assert.deepEqual(
    grow.rings.map((r) => r.height),
    [19, 2, 5, 2]
  )
  assert.equal(grow.applied, 1)
  assert.equal(grow.borrowed, true)
  assert.equal(grow.bone, false)
  assert.equal(grow.limit, 'height')
  const reverse = slideSeam(rows, 1, -0.8)
  assert.deepEqual(
    reverse.rings.map((r) => r.height),
    [19, 2, 4.8, 2.2]
  )
  assert.equal(reverse.applied, -0.8)
  assert.equal(reverse.borrowed, true)
  assert.equal(reverse.limit, undefined)
  assert.equal(reverse.bone, false)
})
test('Reveal the physical elbow stop and core, not ordinary ring or maximum width limits', () => {
  const rows = examples.cannon.rings
  const stop = slideSeam(rows, 0, -0.5, true)
  assert.deepEqual(stop.rings, rows)
  assert.equal(stop.limit, 'elbow')
  assert.equal(stop.bone, true)
  const next = slideSeam(rows, 0, -0.5)
  assert.equal(next.bone, true)
  assert.equal(next.limit, undefined)
  assert.deepEqual(
    next.rings.map((r) => r.height),
    [19, 3.5, 3, 2.5]
  )
  assert.equal(thicken(rows, 1, -0.1).bone, false)
  assert.equal(thicken(rows, 1, -0.2).bone, true)
  assert.equal(thicken(rows, 1, -0.2).limit, 'core')
  assert.equal(thicken(rows, 2, 1).bone, false)
  assert.equal(thicken(rows, 2, 1).limit, 'thickness')
})

test('Flare widens the wrist end independently, and can be pulled back to straight', () => {
  const original = examples.cannon.rings
  const { rings } = flareCollar(original, -1.7)
  assert.equal(rings[0].flare, 4.3)
  assert.equal(rings[0].thickness, 2.5)
  assert.deepEqual(rings.slice(1), original.slice(1))
  assert.equal(ringFrames(rings)[0].radius, ringFrames(original)[0].radius)
  assert.deepEqual(flareCollar(rings, 12).rings, original)
  const straight = flareCollar(rings, -4).rings
  assert.equal(straight[0].flare, undefined)
  assert.equal(ringFrames(straight)[0].radius, ringFrames(straight)[0].rim)
  assert.equal(thicken(flareCollar(straight, 0.1).rings, 0, 0.5).rings[0].flare, undefined)
  for (const [index, flare] of [
    [0, 2.4],
    [0, 6.1],
    [0, 3.05],
    [1, 3],
  ]) {
    const tool = structuredClone(examples.cannon)
    tool.rings[index].flare = flare
    assert.throws(() => apply(tool), /flare/)
  }
})

test('Every short ring can match the flare without widening the elbow', () => {
  const tool = structuredClone(examples.cannon)
  for (let i = 1; i < tool.rings.length; i++) {
    const result = thicken(tool.rings, i, 20)
    assert.equal(result.limit, 'thickness')
    assert.equal(result.rings[i].thickness, 6.7)
    tool.rings = result.rings
  }
  assert.deepEqual(tool.rings[0], examples.cannon.rings[0])
  const frames = ringFrames(tool.rings)
  for (const frame of frames.slice(1)) assert.equal(frame.radius, frames[0].rim)
  validate(apply(tool), catalog)
  tool.rings[1].thickness = 6.8
  assert.throws(() => apply(tool))
})

test('Drag snaps to a smaller rim and fine adjustments can move through it', () => {
  const { rings } = flareCollar(examples.cannon.rings, -1.7)
  assert.equal(rings[0].flare, 4.3)
  const matched = thicken(rings, 1, 3.2, true).rings
  assert.equal(matched[1].thickness, 5)
  assert.equal(thicken(matched, 1, 0.1).rings[1].thickness, 5.1)
  assert.equal(thicken(matched, 1, 0.4, true).rings[1].thickness, 5.4)
})

test('Jet grips share clearance without resizing the gauntlet', () => {
  const tool = examples.cannon
  const moved = resizeJet(tool, 'bell', 20)
  assert.equal(moved.jet.width, 30)
  assert.equal(moved.jet.bell, 22)
  const smaller = resizeJet({ ...tool, jet: moved.jet }, 'width', -30)
  assert.equal(smaller.jet.width, 20)
  assert.equal(smaller.jet.bell, 12)
  assert.equal(resizeJet(tool, 'length', -20).jet.length, 16)
  assert.equal(resizeJet(tool, 'length', 20).jet.length, 29)
  for (const profile of ['square', 'hex', 'round', 'octagon']) {
    const design = apply({ ...tool, jet: { ...smaller.jet, profile } })
    const cap = validate(JSON.parse(JSON.stringify(design)), catalog).slots.forearmR.tool
    assert.equal(cap.jet.profile, profile)
    assert.deepEqual(cap.rings, tool.rings)
  }
  const legacy = { cap: 'cannon', rings: tool.rings }
  apply(legacy)
  assert.deepEqual(resizeJet(legacy, 'length', 0).jet, tool.jet)
  assert.throws(() => apply({ ...examples.wrench, jet: tool.jet }))
  for (const bad of [
    { width: 19.9 },
    { length: 29.1 },
    { bell: 7.9 },
    { width: 20, bell: 12.1 },
    { profile: 'star' },
    { length: 21.05 },
  ])
    assert.throws(() => apply({ ...tool, jet: { ...tool.jet, ...bad } }))
})

test('The flat bell plug is a distinct, independently colored cannon part', () => {
  const tool = { ...examples.cannon, color: '#284455', plugColor: '#31e9fa' }
  const d = validate(JSON.parse(JSON.stringify(apply(tool))), catalog)
  assert.deepEqual(d.slots.forearmR.tool, tool)
  assert.deepEqual(toolKeys(tool, 'forearmR').slice(-2), ['bell_plug_right', 'cap_cannon_right'])
  assert.throws(() => apply({ ...tool, plugColor: 'blue' }))
  assert.throws(() => apply({ ...examples.wrench, plugColor: '#31e9fa' }))
})

test('Removing a stack restores each previous sleeve, including custom dimensions and hands', () => {
  const original = change(fresh(catalog.robots[0]), catalog, [
    {
      part: 'forearm',
      side: 'Left',
      shape: { dimensions: { wristWidth: 18, middleDepth: 14, upperWidth: 15 }, roundness: 86 },
      color: '#aabbcc',
    },
    { part: 'forearm', side: 'Right', shape: { dimensions: {}, roundness: 52 } },
  ])
  const left = change(original, catalog, [{ part: 'forearm', side: 'Left', tool: examples.cannon }])
  const both = change(left, catalog, [{ part: 'forearm', tool: examples.accelerator }])
  const history = [original, left]
  assert.deepEqual(change(both, catalog, sleeveEdits(both, 'Both', history)), original)
  assert.deepEqual(change(left, catalog, sleeveEdits(left, 'Both', history)), original)
  const one = change(both, catalog, sleeveEdits(both, 'Right', history))
  assert.deepEqual(one.slots.forearmR, original.slots.forearmR)
  assert.deepEqual(one.slots.forearmL, both.slots.forearmL)
  assert.ok(!covered(one, 'handR') && covered(one, 'handL'))
  const opened = change(both, catalog, sleeveEdits(both, 'Both', []))
  assert.ok(!covered(opened, 'handR') && !covered(opened, 'handL'))
})
