import { breakwater } from '../src/assembly.ts'
// Package the exact palettes in the viewer, using the same packer as a custom design.
import { readFileSync, writeFileSync } from 'node:fs'
import { strToU8, unzipSync, zipSync } from 'fflate'
import { fresh } from '../src/design.ts'
import { inventory, frameParts } from '../src/assets.ts'
import { pack } from '../src/print.ts'
const catalog = JSON.parse(readFileSync('public/kits/catalog.json'))
globalThis.fetch = async (path) => new Response(readFileSync('public' + path))
for (const robot of catalog.robots) {
  const design = fresh(robot)
  const parts = [...frameParts(catalog, design), ...(await inventory(design, catalog))]
  // Preserve the original physical layout now that the hands are editable slots.
  const order = (p) => (catalog.frame.includes(p.key) ? catalog.frame.indexOf(p.key) : catalog.frame.length)
  parts.sort((a, b) => order(a) - order(b))
  const kit = unzipSync(await pack(parts, 'zip', robot.id, JSON.stringify(design, null, 2)))
  const instructions = [
    robot.name + ' r' + robot.revision,
    '',
    'Print one plate per spool in millimeters at 100%. Keep the supplied orientation.',
    'PLA and PETG are both tested. Try PETG for translucent parts. Choose the matching filament profile.',
    'Use a 0.4 mm nozzle, 0.20 mm layers, 6 walls, 15% gyroid infill, Arachne and random seams.',
    'Use 25 mm/s for first layer and bridges and 50 mm/s for outer walls. Turn off slicer supports and brims.',
    'Check the first layer, bridges and built-in breakaways in the sliced preview before printing.',
    '',
  ]
  if (parts.length !== robot.pieces) throw Error('Wrong kit inventory')
  if (robot.id === 'breakwater') instructions.push(...breakwater, '')
  for (const color of new Set(parts.map((p) => p.color))) {
    const file = color.slice(1) + '/plate.stl'
    const label = robot.filaments[color]
    if (!label || !kit[file]) throw Error('Missing spool for ' + color)
    const keys = parts.filter((p) => p.color === color).map((p) => p.key)
    instructions.push(
      label + ' (' + keys.length + (keys.length === 1 ? ' piece)' : ' pieces)'),
      keys.join(', '),
      ''
    )
    kit[label + '.stl'] = kit[file]
    delete kit[file]
  }
  kit['Print guide.txt'] = strToU8(instructions.join('\n'))
  writeFileSync(
    'public/kits/' + robot.id + '/colors.zip',
    zipSync(kit, { level: 4, mtime: new Date(2020, 0, 1) })
  )
}
