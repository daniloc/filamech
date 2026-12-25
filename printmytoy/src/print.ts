import { strFromU8, strToU8, unzipSync, zipSync } from 'fflate'
import { printGuide } from './assembly.ts'
import { arrays, load, type MeshData } from './assets.ts'

export interface PrintPiece {
  key: string
  file: string
  print?: MeshData
  color: string
  slot: string
}
type Body = ReturnType<typeof arrays>
export function arrange(bodies: Body[]) {
  const boxes = bodies.map(({ positions: v }, id) => {
    const lo = [Infinity, Infinity, Infinity],
      hi = [-Infinity, -Infinity, -Infinity]
    for (let i = 0; i < v.length; i++) {
      const k = i % 3
      lo[k] = Math.min(lo[k], v[i])
      hi[k] = Math.max(hi[k], v[i])
    }
    return { id, lo, hi, w: hi[0] - lo[0], h: hi[1] - lo[1] }
  })
  let x = 0,
    y = 0,
    row = 0,
    max = 0
  const places: number[][] = []
  for (const b of boxes.sort((a, b) => b.h - a.h)) {
    if (x + b.w > 226) {
      x = 0
      y += row + 5
      row = 0
    }
    if (y + b.h > 226 || b.w > 226) throw Error('This layout exceeds the build plate')
    places[b.id] = [x - b.lo[0], y - b.lo[1], -b.lo[2]]
    max = Math.max(max, x + b.w)
    x += b.w + 5
    row = Math.max(row, b.h)
  }
  for (const p of places) {
    p[0] += (256 - max) / 2
    p[1] += (256 - y - row) / 2
  }
  return places
}
export function stl(bodies: Body[]) {
  const offsets = arrange(bodies)
  const data = new Uint8Array(84 + bodies.reduce((n, m) => n + (m.indices.length / 3) * 50, 0))
  const view = new DataView(data.buffer)
  view.setUint32(80, (data.length - 84) / 50, true)
  let cursor = 84
  bodies.forEach(({ indices: f, positions: v }, id) => {
    for (let i = 0; i < f.length; i += 3) {
      const a = 3 * f[i],
        b = 3 * f[i + 1],
        c = 3 * f[i + 2]
      const x = v[b] - v[a],
        y = v[b + 1] - v[a + 1],
        z = v[b + 2] - v[a + 2],
        u = v[c] - v[a],
        w = v[c + 1] - v[a + 1],
        h = v[c + 2] - v[a + 2]
      const nx = y * h - z * w,
        ny = z * u - x * h,
        nz = x * w - y * u,
        mag = Math.hypot(nx, ny, nz) || 1
      view.setFloat32(cursor, nx / mag, true)
      view.setFloat32(cursor + 4, ny / mag, true)
      view.setFloat32(cursor + 8, nz / mag, true)
      cursor += 12
      for (let j = 0; j < 9; j++) {
        const k = j % 3
        view.setFloat32(cursor, v[3 * f[i + Math.floor(j / 3)] + k] + offsets[id][k], true)
        cursor += 4
      }
      cursor += 2
    }
  })
  return data
}
// Preserve the named Bambu object settings and skip targets. The lock uses
// the wrist's frame settings. Each ring and bell plug gets its own mesh and instance.
function toolConfig(config: string, parts: PrintPiece[]) {
  let id = Math.max(...Array.from(config.matchAll(/<object id="(\d+)"/g), (m) => Number(m[1])))
  let identify = Math.max(
    ...Array.from(config.matchAll(/key="identify_id" value="(\d+)"/g), (m) => Number(m[1]))
  )
  for (const side of ['left', 'right']) {
    const names = parts.map((p) => p.key)
    const cap = names.find((k) => k.startsWith('cap_') && k.endsWith('_' + side))
    if (!cap) continue
    const rings = names.filter((k) => /^ring_[1-5]_/.test(k) && k.endsWith('_' + side)).sort()
    const source = 'gauntlet_' + side
    config = config.replaceAll('value="fist_' + side + '"', 'value="' + cap + '"')
    if (!rings.length && cap === 'cap_wrench_' + side && names.includes(source)) continue
    const template = config
      .match(/<object id="\d+">[\s\S]*?<\/object>/g)
      ?.find((s) => s.includes('value="' + source + '"'))
    if (!template || rings.length < 2 || rings.some((k, i) => k !== 'ring_' + (i + 1) + '_' + side))
      throw Error('Incomplete tool stack')
    config = config.replaceAll('value="' + source + '"', 'value="' + rings[0] + '"')
    const extras = rings.slice(1)
    if (cap !== 'cap_wrench_' + side) extras.push('bell_plug_' + side)
    for (const extra of extras) {
      id += 2
      const obj = template
        .replaceAll(source, extra)
        .replace(/<object id="\d+"/, '<object id="' + id + '"')
        .replace(/<part id="\d+"/, '<part id="' + (id - 1) + '"')
      config = config
        .replace('<plate>', obj + '<plate>')
        .replace(
          '</plate>',
          `<model_instance><metadata key="object_id" value="${id}" /><metadata key="instance_id" value="0" /><metadata key="identify_id" value="${++identify}" /></model_instance></plate>`
        )
    }
  }
  return config
}

// Expand the full stack before splitting it, since caps, rings and plugs
// may be on different spools. Preserve IDs and per-object process settings.
function selectObjects(config: string, keys: Set<string>) {
  const ids = new Set<string>()
  const objects = config.replace(/<object id="(\d+)">[\s\S]*?<\/object>/g, (object, id) => {
    const name = object.match(/key="name" value="([^"]+)"/)?.[1]
    if (!name || !keys.has(name)) return ''
    ids.add(id)
    return object
  })
  return objects.replace(/<model_instance>[\s\S]*?<\/model_instance>/g, (instance) =>
    ids.has(instance.match(/key="object_id" value="(\d+)"/)?.[1] ?? '') ? instance : ''
  )
}

function project(
  template: Uint8Array,
  all: PrintPiece[],
  parts: PrintPiece[],
  bodies: Body[],
  color: string
) {
  const files = unzipSync(template)
  const full = toolConfig(strFromU8(files['Metadata/model_settings.config']), all)
  const config = selectObjects(full, new Set(parts.map((p) => p.key)))
  files['Metadata/model_settings.config'] = strToU8(config)
  const path = 'Metadata/project_settings.config'
  const settings = JSON.parse(strFromU8(files[path]))
  settings.filament_colour = [color]
  settings.default_filament_colour = [color]
  settings.enable_prime_tower = '0'
  files[path] = strToU8(JSON.stringify(settings))
  const start = strFromU8(files['3D/3dmodel.model']).split('<resources>')[0]
  const places = arrange(bodies),
    objects = [],
    placed = [],
    used = new Set()
  for (const match of config.matchAll(/<object id="(\d+)">\s*<metadata key="name" value="([^"]+)"/g)) {
    const id = Number(match[1]),
      idx = parts.findIndex((p) => p.key === match[2])
    if (idx < 0 || used.has(idx)) throw Error('Unmatched part ' + match[2])
    used.add(idx)
    const { positions: v, indices: f } = bodies[idx]
    const vertices = [],
      faces = []
    for (let k = 0; k < v.length; k += 3)
      vertices.push(
        '<vertex x="' +
          v[k].toFixed(6) +
          '" y="' +
          v[k + 1].toFixed(6) +
          '" z="' +
          v[k + 2].toFixed(6) +
          '"/>'
      )
    for (let k = 0; k < f.length; k += 3)
      faces.push('<triangle v1="' + f[k] + '" v2="' + f[k + 1] + '" v3="' + f[k + 2] + '"/>')
    objects.push(
      '<object id="' +
        (id - 1) +
        '" type="model"><mesh><vertices>' +
        vertices.join('') +
        '</vertices><triangles>' +
        faces.join('') +
        '</triangles></mesh></object><object id="' +
        id +
        '" type="model"><components><component objectid="' +
        (id - 1) +
        '"/></components></object>'
    )
    placed.push(
      '<item objectid="' +
        id +
        '" transform="1 0 0 0 1 0 0 0 1 ' +
        places[idx].join(' ') +
        '" printable="1"/>'
    )
  }
  if (used.size !== parts.length) throw Error('Incomplete kit')
  files['3D/3dmodel.model'] = strToU8(
    start + '<resources>' + objects.join('') + '</resources><build>' + placed.join('') + '</build></model>'
  )
  return zipSync(files, { level: 3, mtime: new Date(2020, 0, 1) })
}
// Retain exact hex values alongside descriptive names for custom shades.
function customColor(hex: string) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))
  const hi = Math.max(r, g, b),
    range = hi - Math.min(r, g, b)
  let name = hi < 36 ? 'Black' : hi > 229 ? 'White' : 'Gray'
  if (range > 16 && hi >= 36) {
    const hue =
      (60 * ((hi === r ? (g - b) / range : hi === g ? 2 + (b - r) / range : 4 + (r - g) / range) + 6)) % 360
    name = [
      'Red',
      'Orange',
      'Yellow',
      'Lime',
      'Green',
      'Teal',
      'Cyan',
      'Blue',
      'Blue',
      'Purple',
      'Magenta',
      'Pink',
    ][Math.round(hue / 30) % 12]
  }
  return name + ' - ' + hex.slice(1)
}

type KitOptions = {
  labels?: Record<string, string>
  instructions?: string[]
  combined?: Uint8Array
}
export const allParts = 'Alternative/Complete robot - Single color'
const partialPlate = 'Alternative/Selected parts - Single color'

function hex(part: PrintPiece) {
  const value = part.color.toUpperCase()
  if (!/^#[0-9A-F]{6}$/.test(value)) throw Error('Invalid filament color')
  return value
}

type Plate = { name: string; color: string; parts: PrintPiece[] }
export function platePlan(parts: PrintPiece[], labels: KitOptions['labels'] = {}) {
  const names = new Map(Object.entries(labels).map(([k, v]) => [k.toUpperCase(), v]))
  function label(color: string) {
    const value = names.get(color) ?? customColor(color)
    if (!value || /[\\/]/.test(value)) throw Error('Invalid filament name')
    return value
  }
  const frame = parts.filter((p) => p.slot === 'frame')
  const plan: Plate[] = []
  const remaining = parts.filter((p) => p.slot !== 'frame')
  if (frame.length) {
    const color = hex(frame[0])
    if (frame.length !== 11 || frame.some((p) => hex(p) !== color))
      throw Error('Incomplete or mixed skeleton')
    // A tool replaces a fist in the finished design. Keep both standard fists
    // for first play, even if the finished build uses two tools.
    const starter = [...frame]
    for (const key of ['fist_left', 'fist_right']) {
      const file = key + '.part'
      const i = remaining.findIndex((p) => p.key === key && p.file === file && !p.print && hex(p) === color)
      starter.push(i < 0 ? { key, file, color, slot: 'frame' } : remaining.splice(i, 1)[0])
    }
    plan.push({ name: '01 Skeleton - ' + label(color), color, parts: starter })
  }
  const groups = new Map<string, PrintPiece[]>()
  for (const p of remaining) {
    const color = hex(p)
    if (!groups.has(color)) groups.set(color, [])
    groups.get(color)!.push(p)
  }
  // Print the main armor before small accent plates.
  for (const [color, row] of [...groups].sort((a, b) => b[1].length - a[1].length)) {
    const keys = row.map((p) => p.key)
    const role = keys.every((k) => k === 'visor')
      ? 'Visor'
      : keys.every((k) => /^(cap_|ring_|bell_plug_|fist_)/.test(k))
        ? 'Tools'
        : keys.every((k) => /^(boot_|pelvis_|cap_wrench_)/.test(k)) && keys.some((k) => k.startsWith('boot_'))
          ? 'Boots & accessories'
          : 'Armor'
    const name = String(plan.length + 1).padStart(2, '0') + ' ' + role + ' - ' + label(color)
    plan.push({ name, color, parts: row })
  }
  return plan
}

async function renderer(parts: PrintPiece[], format: string) {
  const r = format === '3mf' ? await fetch('/kits/template.3mf') : undefined
  if (r && !r.ok) throw Error('Bambu template unavailable')
  const template = r && new Uint8Array(await r.arrayBuffer())
  if (template && parts.length < 33) throw Error('Incomplete kit')
  const cache = new Map<PrintPiece, Promise<Body>>()
  function body(p: PrintPiece) {
    if (!cache.has(p))
      cache.set(p, p.print ? Promise.resolve(arrays(p.print)) : load<MeshData>(p.file).then(arrays))
    return cache.get(p)!
  }
  return async (plate?: Plate) => {
    const selected = plate?.parts ?? parts
    const bodies = await Promise.all(selected.map(body))
    if (!template) return stl(bodies)
    const color = plate?.color ?? (parts.every((p) => hex(p) === hex(parts[0])) ? hex(parts[0]) : '#F6F6F2')
    // The starter uses the unmodified hand template, independent of equipped tools.
    const source = plate && selected.some((p) => p.slot === 'frame') ? selected : parts
    return project(template, source, selected, bodies, color)
  }
}

export async function kitArchive(
  parts: PrintPiece[],
  format: string,
  design: string,
  options: KitOptions = {}
) {
  const plan = platePlan(parts, options.labels)
  const full = parts.some((p) => p.slot === 'frame')
  const render = await renderer(parts, format)
  const alternative = (full ? allParts : partialPlate) + '.' + format
  const files: Record<string, Uint8Array> = {}
  const guide: string[] = []
  if (full)
    guide.push(
      'Start with 01 Skeleton. Print the next plate while you assemble the frame.',
      'Press both fists into the wrists to start posing. Pull them out before fitting sleeves or tools.',
      'Print each remaining numbered plate once. Keep any spare fists for swapping tools.',
      'Already have a skeleton and fists? Start with 02.',
      ''
    )
  if (plan.length > 1)
    guide.push(
      full
        ? 'For a single-color robot in one print, skip all numbered plates.'
        : 'Print each numbered plate once, or use the single-color alternative.',
      'One-plate alternative · ' + alternative,
      ''
    )
  for (const plate of plan) {
    const file = plate.name + '.' + format
    const row = plate.parts
    files[file] = await render(plate)
    guide.push(
      file + ' (' + row.length + (row.length === 1 ? ' piece)' : ' pieces)'),
      row.map((p) => p.key).join(', '),
      ''
    )
  }
  if (plan.length > 1) files[alternative] = options.combined ?? (await render())
  guide.push(printGuide(full, format), '', ...(options.instructions ?? []))
  files['Print guide.txt'] = strToU8(guide.join('\n'))
  files['design.json'] = strToU8(design)
  return zipSync(files, { level: format === '3mf' ? 0 : 4, mtime: new Date(2020, 0, 1) })
}

export async function pack(parts: PrintPiece[], format: string, _base: string, design: string) {
  if (format === 'zip') return kitArchive(parts, 'stl', design)
  return (await renderer(parts, format))()
}
