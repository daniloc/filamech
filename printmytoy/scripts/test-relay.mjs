// Uses the real editor connection and MCP client against a local Wrangler instance.
import assert from 'node:assert/strict'
import { Client } from '@modelcontextprotocol/sdk/client/index.js'
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js'
import { connect } from '../src/live.ts'
import { fresh, assertRevision } from '../src/design.ts'
import { readFileSync, writeFileSync } from 'node:fs'
import { pack } from '../src/print.ts'
import { inventory, frameParts } from '../src/assets.ts'
const port = process.env.PMT_CONTAINER === '1' ? 8801 : Number(process.env.PMT_PORT ?? 8797)
const origin = 'http://127.0.0.1:' + port
globalThis.location = new URL(origin)
const realFetch = globalThis.fetch
globalThis.fetch = (resource, init) =>
  realFetch(typeof resource === 'string' ? new URL(resource, origin) : resource, init)
const catalog = await fetch('/kits/catalog.json').then((r) => r.json())
let accepted, previewTime, started
let revision = 1,
  design = fresh(catalog.robots.find((r) => r.id === 'prism'))
const { promise, resolve, reject } = Promise.withResolvers()
const owner = connect(
  catalog,
  () => ({ design, revision }),
  async (next, rev) => {
    const result = await inventory(next, catalog, () => {
      if (started !== undefined) previewTime ??= Date.now() - started
    })
    accepted = result
    assertRevision(rev, revision)
    design = next
    revision++
  },
  (msg, url) => {
    if (url) resolve(new URL(url))
    if (msg === 'Disconnected') reject(Error(msg))
  }
)
const client = new Client({ name: 'editor-test', version: '1' })
const timeout = setTimeout(() => reject(Error('Relay timeout')), 5000)
try {
  const url = await promise
  assert.equal((await fetch(url.pathname, { method: 'POST' })).status, 403)
  await client.connect(new StreamableHTTPClientTransport(url))
  const { tools } = await client.listTools()
  assert.deepEqual(tools.map((t) => t.name).sort(), [
    'build_tool_gauntlet',
    'describe_armor',
    'design_armor',
    'edit_armor',
    'preview_robot',
    'read_design',
  ])
  const call = (name, args) => client.callTool({ name, arguments: args }, undefined, { timeout: 55000 })
  const read = await call('read_design', {})
  assert.equal(JSON.parse(read.content[0].text).revision, 1)
  assert.ok(!('profile' in JSON.parse(read.content[0].text)))
  const shape = {
    dimensions: {
      wristWidth: 18,
      wristDepth: 18,
      middleWidth: 16,
      middleDepth: 16,
      upperWidth: 15,
      upperDepth: 15,
    },
    roundness: 86,
  }
  const build = await call('design_armor', { revision, edits: [{ part: 'forearm', side: 'Left', shape }] })
  assert.ok(!build.isError, build.content[0].text)
  assert.deepEqual(design.slots.forearmL.shape, shape)
  assert.equal(design.slots.forearmR.shape, undefined)
  const edits = [{ part: 'chest', kit: 'maintenance' }]
  assert.ok((await call('edit_armor', { revision: 1, edits })).isError)
  assert.ok((await call('edit_armor', { revision, edits: [{ part: 'head', kit: 'bad' }] })).isError)
  assert.ok(!(await call('edit_armor', { revision, edits })).isError)
  assert.equal(design.slots.chest.kit, 'maintenance')
  assert.equal(revision, 3)
  const batch = JSON.parse(readFileSync('tests/armor.json'))
  for (const { part } of batch) {
    const limits = await call('describe_armor', { part })
    assert.equal(JSON.parse(limits.content[0].text).part, part)
  }
  started = Date.now()
  const created = await call('design_armor', { revision, edits: batch })
  assert.ok(!created.isError, created.content[0].text)
  assert.ok(Number.isFinite(previewTime))
  console.log('First preview in', previewTime, 'ms, all checks in', Date.now() - started, 'ms')
  assert.equal(accepted.filter((p) => p.print).length, 22)
  assert.equal(accepted.checks.L.poses, 133)
  assert.equal(accepted.checks.R.poses, 133)
  assert.equal(revision, 4)
  const full = [...frameParts(catalog, design), ...accepted]
  const project = await pack(full, '3mf', design.base, JSON.stringify(design))
  if (process.env.PMT_SAMPLE) {
    writeFileSync(process.env.PMT_SAMPLE, project)
    writeFileSync(process.env.PMT_SAMPLE + '.json', JSON.stringify(design, null, 2))
  }
  const invalid = await call('design_armor', {
    revision,
    edits: [{ part: 'head', shape: { visor: 'X', dimensions: { visorHeight: 2 } } }],
  })
  assert.ok(invalid.isError)
  assert.equal(revision, 4)
  const refined = await call('design_armor', {
    revision,
    edits: [{ part: 'hand', side: 'Right', refine: true, shape: { dimensions: { rise: 1.2 } } }],
  })
  assert.ok(!refined.isError, refined.content[0].text)
  assert.equal(design.slots.handR.shape.dimensions.rise, 1.2)
  assert.equal(design.slots.handL.shape.dimensions.rise, 2.2)
  assert.equal(design.slots.handR.shape.dimensions.wristWidth, 4.5)
  // Exercise the same diver recipe as the gallery, via the actual MCP contract.
  design = JSON.parse(readFileSync('public/examples/breakwater.json'))
  revision++
  const description = await call('describe_armor', { part: 'forearm' })
  const { wrench, cannon, accelerator } = JSON.parse(description.content[0].text).tool.examples
  assert.equal(cannon.rings[0].flare, 6)
  assert.equal(cannon.rings[2].thickness, 6.7)
  assert.deepEqual(cannon.jet, { profile: 'round', width: 27.6, bell: 14.6, length: 22 })
  const invalidTool = structuredClone(wrench)
  invalidTool.rings[1].height = 3
  const before = revision
  assert.ok((await call('build_tool_gauntlet', { revision, side: 'Right', tool: invalidTool })).isError)
  assert.equal(revision, before)
  const fitted = await call('build_tool_gauntlet', { revision, side: 'Right', tool: wrench })
  assert.ok(!fitted.isError, fitted.content[0].text)
  assert.equal(accepted.length, 25)
  assert.ok(accepted.some((p) => p.key === 'fist_left'))
  assert.ok(!accepted.some((p) => p.key === 'fist_right'))
  cannon.plugColor = '#33f4ec'
  const both = await call('edit_armor', {
    revision,
    edits: [{ part: 'forearm', side: 'Left', tool: cannon }],
  })
  assert.ok(!both.isError, both.content[0].text)
  assert.equal(design.slots.forearmL.tool.rings[0].flare, 6)
  assert.equal(design.slots.forearmL.tool.rings[2].thickness, 6.7)
  assert.deepEqual(design.slots.forearmL.tool.jet, cannon.jet)
  const toolParts = [...frameParts(catalog, design), ...accepted]
  assert.equal(toolParts.length, 40)
  assert.equal(design.slots.forearmL.tool.plugColor, cannon.plugColor)
  assert.equal(toolParts.find((p) => p.key === 'bell_plug_left').color, cannon.plugColor)
  assert.notEqual(toolParts.find((p) => p.key === 'cap_cannon_left').color, cannon.plugColor)
  assert.equal(accepted.filter((p) => p.key.startsWith('ring_')).length, 8)
  assert.ok(!accepted.some((p) => p.key.startsWith('fist_')))
  const recipe = JSON.stringify(design, null, 2)
  const assembled = await pack(toolParts, '3mf', design.base, recipe)
  const { unzipSync, strFromU8 } = await import('fflate')
  const contents = unzipSync(assembled)
  const config = strFromU8(contents['Metadata/model_settings.config'])
  const model = strFromU8(contents['3D/3dmodel.model'])
  assert.equal(config.match(/<model_instance>/g).length, 40)
  assert.equal(model.match(/<item /g).length, 40)
  assert.equal(new Set([...model.matchAll(/<object id="(\d+)"/g)].map((m) => m[1])).size, 80)
  for (const p of toolParts) assert.ok(config.includes('value="' + p.key + '"'))
  if (process.env.PMT_TOOLS) {
    const name = process.env.PMT_TOOLS
    writeFileSync(name + '.3mf', assembled)
    writeFileSync(name + '.json', recipe)
    for (const format of ['zip', 'stl'])
      writeFileSync(name + '.' + format, await pack(toolParts, format, design.base, recipe))
  }
  console.log('Breakwater wrench and cannon, 40 parts,', accepted.checks)
  const coil = await call('build_tool_gauntlet', { revision, side: 'Left', tool: accelerator })
  assert.ok(!coil.isError, coil.content[0].text)
  const cap = accepted.find((p) => p.key === 'cap_accelerator_left')
  assert.ok(cap.jetMoves)
  assert.equal(cap.color, accelerator.color)
  assert.equal(accepted.find((p) => p.key === 'bell_plug_left').color, accelerator.plugColor)
  assert.ok(!accepted.some((p) => p.key === 'cap_cannon_left'))
  const plate = await pack(
    [...frameParts(catalog, design), ...accepted],
    '3mf',
    design.base,
    JSON.stringify(design)
  )
  const settings = strFromU8(unzipSync(plate)['Metadata/model_settings.config'])
  assert.match(settings, /value="cap_accelerator_left"/)
  assert.match(settings, /value="bell_plug_left"/)
  assert.doesNotMatch(settings, /value="cap_cannon_left"/)
  if (process.env.PMT_TOOLS) writeFileSync(process.env.PMT_TOOLS + '-accelerator.3mf', plate)
  console.log('Accelerator fitted and exported with plug')
  await new Promise((resolve) => {
    owner.onclose = resolve
    owner.close()
  })
  assert.equal((await fetch(url, { method: 'POST' })).status, 403)
  console.log('MCP reads, parametric sleeve, kit edit, revision conflict, invalid kit and revocation passed')
} finally {
  clearTimeout(timeout)
  owner.close()
  await client.close()
}
