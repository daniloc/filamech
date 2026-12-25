import { armGuide, zipName } from '../src/assembly.ts'
// Package the exact palettes in the viewer, using the same packer as a custom design.
import { readFileSync, writeFileSync } from 'node:fs'
import { fresh } from '../src/design.ts'
import { inventory, frameParts } from '../src/assets.ts'
import { pack, kitArchive, platePlan } from '../src/print.ts'
const root = process.argv[2] ?? 'public/kits'
const catalog = JSON.parse(readFileSync(root + '/catalog.json'))
globalThis.fetch = async (path) => new Response(readFileSync(root + path.slice('/kits'.length)))
for (const robot of catalog.robots) {
  const design = fresh(robot)
  const parts = [...frameParts(catalog, design), ...(await inventory(design, catalog))]
  robot.plates = platePlan(parts, robot.filaments).map(({ name, color, parts }) => ({
    name,
    color,
    keys: parts.map((p) => p.key),
  }))
  // Use exactly the editor's order, filament mapping and single-plate layout.
  const project = await pack(parts, '3mf', robot.id, JSON.stringify(design))
  writeFileSync(root + '/' + robot.id + '/robot.3mf', project)
  for (const format of ['3mf', 'stl']) {
    const combined = format === '3mf' ? project : readFileSync(root + '/' + robot.id + '/robot.stl')
    const zip = await kitArchive(parts, format, JSON.stringify(design, null, 2), {
      combined,
      labels: robot.filaments,
      instructions: [robot.name + ' r' + robot.revision, ...armGuide[robot.id]],
    })
    writeFileSync(root + '/' + robot.id + '/' + zipName(format), zip)
  }
}
writeFileSync(root + '/catalog.json', JSON.stringify(catalog, null, 2))
