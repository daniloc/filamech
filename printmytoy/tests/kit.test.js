import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { strFromU8, unzipSync } from 'fflate'
import { change, fresh, confirmed, assertRevision, steps, validate } from '../src/design.ts'
import { frameParts, inventory } from '../src/assets.ts'
import { zipName } from '../src/assembly.ts'
import { pack, arrange, allParts, kitArchive, platePlan } from '../src/print.ts'
const bytes = (path) => readFileSync('public' + path)
const catalog = JSON.parse(bytes('/kits/catalog.json'))
const [robot, second] = catalog.robots
const base = fresh(robot)
globalThis.fetch = async (path) => new Response(bytes(path))

test('Only checked profiles enter the design', async () => {
  for (const wrist of steps[0])
    for (const middle of steps[1])
      for (const elbow of steps[2])
        for (const round of steps[3]) {
          const profile = [wrist, middle, elbow, round]
          const design = change(base, catalog, [{ part: 'forearm', profile }])
          const cuff = (await inventory(design, catalog)).find((p) => p.slot === 'forearmL')
          assert.ok(bytes('/kits/' + cuff.file).length > 512)
        }
  for (const edit of [
    { part: 'foot', profile: [16, 16, 17, 20] },
    { part: 'forearm', profile: [0, 16, 17, 20] },
    { part: 'head', kit: '../external' },
    { part: 'pelvis', mesh: 'raw' },
    { part: 'shin', color: 'url(x)' },
    { part: 'head', shape: { dimensions: { browWidth: 100 } } },
    { part: 'chest', shape: { dimensions: { ribsWidth: 22.05 } } },
    { part: 'chest_back', side: 'Right', shape: { roundness: 10 } },
    { part: 'foot', shape: { dimensions: { bulk: 40.5 } } },
    { part: 'hand', shape: { surface: 'faceted' } },
    { part: 'forearm', shape: { mesh: 'raw' } },
    { part: 'thigh', shape: { dimensions: { socket: 1 } } },
    { part: 'upper_arm', shape: { creases: ['unlisted'] } },
    { part: 'forearm', refine: true, shape: { roundness: 45 } },
  ]) {
    assert.throws(() => change(base, catalog, [{ part: 'head', color: '#112233' }, edit]))
  }
  assert.throws(() => validate({ ...base, slots: {} }, catalog))
  assert.deepEqual(base, fresh(robot))
})
test('Agent edits require the current revision', () => {
  assertRevision(4, 4)
  assert.throws(() => assertRevision(4, 5), /revision 5/)
})
test('Approval follows the exact downloads', () => {
  for (const r of catalog.robots) {
    for (const ext of ['3mf', 'stl'])
      assert.equal(
        createHash('sha256')
          .update(bytes('/kits/' + r.id + '/' + zipName(ext)))
          .digest('hex'),
        r.files[ext]
      )
    const physical = { files: { ...r.files }, evidence: 'bench record' }
    assert.equal(confirmed({ ...r, physical }), true)
    physical.files.stl = 'obsolete'
    assert.equal(confirmed({ ...r, physical }), false)
    assert.equal(confirmed({ ...r, physical: null }), false)
  }
})
test('One plate preserves frame and armor settings', async () => {
  for (const r of catalog.robots) {
    const design =
      r.slots || r.id === 'prism'
        ? change(fresh(r), catalog, [{ part: 'head', color: '#017adb' }])
        : change(fresh(r), catalog, [
            { part: 'forearm', side: 'Left', profile: [18, 16, 17, 85] },
            { part: 'shin', kit: second.id },
          ])
    const parts = [...frameParts(catalog, design), ...(await inventory(design, catalog))]
    const count = { maintenance: 33, prism: 37, breakwater: 38 }[r.id]
    assert.equal(r.pieces, count)
    assert.equal(new Set(parts.map((p) => p.key)).size, count)
    const file = await pack(parts, '3mf', r.id, JSON.stringify(design))
    if (process.env.PMT_SAMPLE && r === robot) writeFileSync(process.env.PMT_SAMPLE, file)
    const stockParts = [...frameParts(catalog, fresh(r)), ...(await inventory(fresh(r), catalog))]
    for (const [archive, expected] of [
      [bytes('/kits/' + r.id + '/robot.3mf'), stockParts],
      [file, parts],
    ]) {
      const zip = unzipSync(archive)
      const model = strFromU8(zip['3D/3dmodel.model'])
      assert.equal(model.match(/<item /g).length, count)
      assert.equal(model.match(/<mesh>/g).length, count)
      const config = strFromU8(zip['Metadata/model_settings.config'])
      assert.equal(config.match(/<plate>/g).length, 1)
      const settings = JSON.parse(strFromU8(zip['Metadata/project_settings.config']))
      assert.equal(settings.filament_colour.length, 1)
      assert.equal(settings.enable_prime_tower, '0')
      assert.equal(settings.filament_settings_id.length, 1)
      assert.equal(settings.flush_volumes_matrix.length, 1)
      const matches = [...config.matchAll(/<object id="(\d+)">([\s\S]*?)<\/object>/g)]
      assert.equal(matches.length, count)
      for (const [, id, meta] of matches) {
        const name = meta.match(/key="name" value="([^"]+)"/)[1]
        assert.ok(expected.some((p) => p.key === name))
        assert.match(meta, /key="extruder" value="1"/)
        assert.equal(meta.match(/key="layer_height" value="([^"]+)"/)[1], name === 'visor' ? '0.12' : '0.2')
        assert.ok(model.includes('<item objectid="' + id + '"'))
        assert.equal(
          meta.match(/key="wall_loops" value="(\d+)"/)[1],
          catalog.frame.includes(name) || name.startsWith('cap_') ? '6' : '2'
        )
      }
    }
    const stl = await pack(parts, 'stl', r.id, '')
    assert.equal(stl.byteLength, 84 + new DataView(stl.buffer).getUint32(80, true) * 50)
    const split = unzipSync(await pack(parts, 'zip', r.id, JSON.stringify(design)))
    assert.deepEqual(JSON.parse(strFromU8(split['design.json'])), design)
    assert.equal(Object.keys(split).length, platePlan(parts).length + 3)
    const guide = strFromU8(split['Print guide.txt'])
    assert.match(guide, /Skeleton material\nPLA for display.*holding strength/)
    assert.match(guide, /PETG for heavy play.*grip/)
    assert.match(guide, /Armor\nPLA and PETG both work well for armor.*translucent parts/)
    assert.doesNotMatch(guide, /match.*filament/i)
    assert.match(guide, /Pick a color for each part/)
    const stock = unzipSync(bytes('/kits/' + r.id + '/colors.zip'))
    const stockGuide = strFromU8(stock['Print guide.txt'])
    assert.match(stockGuide, /skip all numbered plates/)
    assert.ok(stockGuide.includes('01 Skeleton - ' + r.filaments[r.colors[1]] + '.stl'))
  }
  assert.throws(() => arrange([{ positions: [0, 0, 0, 235, 5, 5] }]), /exceeds/)
})

test('Custom outlines refine one side without altering the original or opposite limb', () => {
  const edits = JSON.parse(readFileSync('tests/armor.json'))
  const suit = change(base, catalog, edits)
  assert.equal(Object.values(suit.slots).filter((p) => p.shape).length, 16)
  const refined = change(suit, catalog, [
    { part: 'shin', side: 'Right', refine: true, shape: { calf: { calfWidth: 15 } } },
    { part: 'forearm', side: 'Left', profile: [14, 14, 15, 20] },
    { part: 'chest', kit: second.id },
  ])
  assert.deepEqual(refined.slots.shinL, suit.slots.shinL)
  assert.deepEqual(refined.slots.shinR.shape.calf, { calfDepth: 18.1, calfWidth: 15 })
  assert.equal(refined.slots.shinR.shape.dimensions.calfWidth, 15.4)
  assert.equal(refined.slots.forearmL.shape, undefined)
  assert.deepEqual(refined.slots.forearmR, suit.slots.forearmR)
  assert.equal(refined.slots.chest.shape, undefined)
  assert.deepEqual(refined.slots.chest_back, suit.slots.chest_back)
  assert.deepEqual(suit, change(base, catalog, edits))
})

test('An earlier v1 design keeps the torso finish and frame-colored hands', () => {
  const old = change(base, catalog, [{ part: 'chest', kit: second.id, color: '#998877' }])
  for (const k of ['chest_back', 'handL', 'handR']) delete old.slots[k]
  const loaded = validate(old, catalog)
  assert.deepEqual(loaded.slots.chest_back, loaded.slots.chest)
  assert.notEqual(loaded.slots.chest_back, loaded.slots.chest)
  assert.deepEqual(loaded.slots.handL, { kit: base.base })
  assert.deepEqual(loaded.slots.handR, { kit: base.base })
})

test('A preview alone cannot become an export or enter the checked cache', async () => {
  const original = globalThis.fetch
  const d = change(base, catalog, [{ part: 'hand', side: 'Left', shape: { dimensions: { rise: 2 } } }])
  let calls = 0,
    previews = 0
  globalThis.fetch = (path) => {
    if (path !== '/live/armor') return original(path)
    calls++
    return new Response(
      JSON.stringify({ preview: 'handL', pieces: [{ key: 'fist_left', trim: false, mesh: ['', ''] }] }) +
        '\n' +
        (calls === 1 ? '{"error":"joint collision"}\n' : ''),
      { headers: { 'Content-Type': 'application/x-ndjson' } }
    )
  }
  const check = () =>
    inventory(d, catalog, (rows) => {
      previews++
      const hand = rows.find((r) => r.slot === 'handL')
      assert.equal(hand.print, undefined)
      assert.equal(hand.file, '')
    })
  try {
    await assert.rejects(check(), /joint collision/)
    await assert.rejects(check(), /closed before checks/)
    assert.equal(calls, 2)
    assert.equal(previews, 2)
  } finally {
    globalThis.fetch = original
  }
})

test('Breakwater keeps its published fit proof only for unchanged geometry', async () => {
  const kit = catalog.robots[2]
  assert.equal(kit.id, 'breakwater')
  const suit = fresh(kit)
  const rendered = await inventory(suit, catalog)
  assert.equal(rendered.length, 27)
  assert.equal(rendered.checks.L.poses + rendered.checks.R.poses, 266)
  assert.ok(rendered.every((p) => p.file.startsWith('breakwater/') && !p.key.startsWith('fist_')))
  assert.equal(rendered.filter((p) => p.key.startsWith('ring_')).length, 6)
  assert.equal(rendered.find((p) => p.key === 'bell_plug_left').color, suit.colors[2])
  assert.ok(rendered.some((p) => p.key === 'cap_wrench_right'))
  assert.ok(rendered.some((p) => p.key === 'cap_cannon_left'))
  const other = change(base, catalog, [{ part: 'forearm', kit: 'breakwater' }])
  assert.deepEqual(other.slots.forearmL, suit.slots.forearmL)
  assert.deepEqual(other.slots.forearmR, suit.slots.forearmR)
  const original = globalThis.fetch
  globalThis.fetch = (path) => {
    if (path === '/live/armor') throw Error('Fresh CAD check requested')
    return original(path)
  }
  try {
    suit.slots.forearmL.tool.jet.length = 22
    assert.equal(fresh(kit).slots.forearmL.tool.jet.length, 21)
    await assert.rejects(inventory(suit, catalog), /Fresh CAD check requested/)
  } finally {
    globalThis.fetch = original
  }
})

test('Stock tools preserve the opposite hand, source sleeves and spool assignments', async () => {
  const m = fresh(robot)
  const maintenance = await inventory(m, catalog)
  const wrench = maintenance.find((p) => p.key === 'cap_wrench_right')
  assert.equal(wrench.slot, 'handR')
  assert.equal(wrench.color, robot.colors[1])
  assert.ok(maintenance.some((p) => p.key === 'gauntlet_right'))
  assert.ok(maintenance.some((p) => p.key === 'fist_left'))
  assert.ok(!maintenance.some((p) => p.key === 'fist_right' || p.key.startsWith('ring_')))
  const bare = change(m, catalog, [{ part: 'hand', side: 'Right', kit: 'maintenance' }])
  const fists = await inventory(bare, catalog)
  assert.ok(fists.some((p) => p.key === 'fist_right'))
  assert.deepEqual(
    fists.find((p) => p.key === 'gauntlet_right'),
    maintenance.find((p) => p.key === 'gauntlet_right')
  )
  assert.throws(() => change(m, catalog, [{ part: 'forearm', wrist: 'wrench' }]))
  assert.throws(() => change(m, catalog, [{ part: 'hand', wrist: 'invalid' }]))
  const prism = fresh(second)
  const parts = await inventory(prism, catalog)
  assert.equal(parts.find((p) => p.key === 'cap_accelerator_left').color, '#c07142')
  assert.equal(parts.find((p) => p.key === 'bell_plug_left').color, '#10335a')
  assert.ok(parts.some((p) => p.key === 'fist_right'))
  assert.ok(!parts.some((p) => p.key === 'fist_left' || p.key === 'gauntlet_left'))
  const restored = change(prism, catalog, [{ part: 'forearm', side: 'Left', kit: 'prism' }])
  const stock = await inventory(restored, catalog)
  assert.ok(stock.some((p) => p.key === 'gauntlet_left'))
  assert.ok(stock.some((p) => p.key === 'fist_left'))
  const file = await pack(
    [...frameParts(catalog, restored), ...stock],
    '3mf',
    restored.base,
    JSON.stringify(restored)
  )
  const config = strFromU8(unzipSync(file)['Metadata/model_settings.config'])
  assert.doesNotMatch(config, /cap_|ring_1_|bell_plug_/)
  assert.equal(config.match(/<model_instance>/g).length, 33)
})

test('One color uses a single spool even with mixed case and keeps the fine visor', async () => {
  const parts = [...frameParts(catalog, base), ...(await inventory(base, catalog))].map((p, i) => ({
    ...p,
    color: i % 2 ? '#10AbCD' : '#10abcd',
  }))
  const zip = unzipSync(await pack(parts, '3mf', robot.id, ''))
  const settings = JSON.parse(strFromU8(zip['Metadata/project_settings.config']))
  assert.deepEqual(settings.filament_colour, ['#10ABCD'])
  assert.equal(settings.enable_prime_tower, '0')
  const config = strFromU8(zip['Metadata/model_settings.config'])
  assert.equal(config.match(/key="extruder" value="1"/g).length, parts.length)
  assert.match(
    config,
    /key="name" value="visor"[^<]*(?:<metadata [^>]*>)*<metadata key="layer_height" value="0\.12"/
  )
})

function checkColorProject(file, hex, parts) {
  const project = unzipSync(file)
  const settings = JSON.parse(strFromU8(project['Metadata/project_settings.config']))
  assert.deepEqual(settings.filament_colour, [hex.toUpperCase()])
  assert.equal(settings.enable_prime_tower, '0')
  const config = strFromU8(project['Metadata/model_settings.config'])
  assert.equal(config.match(/<plate>/g).length, 1)
  const names = [...config.matchAll(/<object id="\d+">([\s\S]*?)<\/object>/g)].map(([, object]) => {
    const key = object.match(/key="name" value="([^"]+)"/)[1]
    assert.match(object, /key="extruder" value="1"/)
    assert.equal(object.match(/key="layer_height" value="([^"]+)"/)[1], key === 'visor' ? '0.12' : '0.2')
    return key
  })
  assert.deepEqual(names.sort(), parts.map((p) => p.key).sort())
}

test('Every starter has both fists, followed by the remaining parts grouped by color', async () => {
  for (const r of catalog.robots) {
    const d = fresh(r)
    const parts = [...frameParts(catalog, d), ...(await inventory(d, catalog))]
    const plan = platePlan(parts, r.filaments)
    const [starter, ...rest] = plan
    assert.equal(starter.name, '01 Skeleton - ' + r.filaments[d.colors[1]])
    assert.deepEqual(starter.parts.map((p) => p.key).sort(), [...catalog.frame].sort())
    assert.equal(new Set(rest.map((row) => row.color)).size, rest.length)
    assert.deepEqual(
      rest.flatMap((row) => row.parts.map((p) => p.key)).sort(),
      parts
        .filter((p) => !catalog.frame.includes(p.key))
        .map((p) => p.key)
        .sort()
    )
    for (const ext of ['3mf', 'stl']) {
      const path = '/kits/' + r.id + '/'
      const kit = unzipSync(bytes(path + zipName(ext)))
      assert.equal(Object.keys(kit).length, plan.length + 3)
      assert.ok(bytes(path + 'robot.' + ext).equals(kit[allParts + '.' + ext]))
      for (const { name, color, parts: group } of plan) {
        assert.ok(name.endsWith(r.filaments[color.toLowerCase()]))
        assert.ok(group.every((p) => p.color.toUpperCase() === color))
        const file = kit[name + '.' + ext]
        if (ext === '3mf') checkColorProject(file, color, group)
        else assert.deepEqual(file, await pack(group, 'stl', r.id, ''))
      }
    }
  }
})

test('Custom shades and painted fists survive the separate standard skeleton', async () => {
  const parts = [...frameParts(catalog, base), ...(await inventory(base, catalog))].map((p) => ({
    ...p,
    color: p.slot === 'frame' ? '#017ADC' : p.key.startsWith('fist_') ? '#017adb' : '#017ADB',
  }))
  const kit = unzipSync(await kitArchive(parts, '3mf', JSON.stringify(base)))
  assert.equal(Object.keys(kit).length, 5)
  checkColorProject(
    kit['01 Skeleton - Blue - 017ADC.3mf'],
    '#017ADC',
    catalog.frame.map((key) => ({ key }))
  )
  checkColorProject(
    kit['02 Armor - Blue - 017ADB.3mf'],
    '#017ADB',
    parts.filter((p) => p.slot !== 'frame')
  )
  checkColorProject(kit[allParts + '.3mf'], '#F6F6F2', parts)
  const single = platePlan(parts.map((p) => ({ ...p, color: '#000000' })))
  assert.equal(single.length, 2)
  assert.ok(single[1].parts.every((p) => !p.key.startsWith('fist_')))
})

test('First play counts the skeleton once and the full build excludes the alternative', async () => {
  const { buildUsage } = await import('../src/usage.ts')
  const alternative = { seconds: 8900, grams: 45 }
  const starter = { seconds: 5965, grams: 18.59 }
  const usage = buildUsage({
    plates: [starter, { seconds: 101, grams: 10 }, { seconds: 155, grams: 5 }],
    alternative,
  })
  assert.deepEqual(usage, { starter, total: { seconds: 6221, grams: 33.59 }, alternative })
})
