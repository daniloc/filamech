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
  const config = parts === all ? full : selectObjects(full, new Set(parts.map((p) => p.key)))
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
  if (used.size !== parts.length || all.length < 33) throw Error('Incomplete kit')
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
export const allParts = 'All parts - Single color'

async function plates(parts: PrintPiece[], format: string) {
  const bodies = await Promise.all(parts.map(async (p) => arrays(p.print ?? (await load<MeshData>(p.file)))))
  const groups = new Map<string, number[]>()
  for (const [i, p] of parts.entries()) {
    const hex = p.color.toUpperCase()
    if (!/^#[0-9A-F]{6}$/.test(hex)) throw Error('Invalid filament color')
    if (!groups.has(hex)) groups.set(hex, [])
    groups.get(hex)!.push(i)
  }
  const r = format === '3mf' ? await fetch('/kits/template.3mf') : undefined
  if (r && !r.ok) throw Error('Bambu template unavailable')
  const template = r && new Uint8Array(await r.arrayBuffer())
  function render(indices?: number[]) {
    const selected = indices ? indices.map((i) => parts[i]) : parts
    const meshes = indices ? indices.map((i) => bodies[i]) : bodies
    if (!template) return stl(meshes)
    const color = indices || groups.size === 1 ? selected[0].color.toUpperCase() : '#F6F6F2'
    return project(template, parts, selected, meshes, color)
  }
  return { render, groups }
}

export async function kitArchive(
  parts: PrintPiece[],
  format: string,
  design: string,
  options: KitOptions = {}
) {
  const { render, groups } = await plates(parts, format)
  const files: Record<string, Uint8Array> = { 'design.json': strToU8(design) }
  const labels = new Map(
    Object.entries(options.labels ?? {}).map(([key, value]) => [key.toUpperCase(), value])
  )
  const guide: string[] = []
  if (groups.size > 1) {
    files[allParts + '.' + format] = options.combined ?? render()
    guide.push(
      'Choose one way to print.',
      'For one color, print only ' + allParts + '.' + format + '.',
      'For the pictured colors, print each color file once and skip the all-parts file.',
      ''
    )
  }
  for (const [hex, indices] of groups) {
    const label = labels.get(hex) ?? customColor(hex)
    const file = label + '.' + format
    if (files[file] || /[\\/]/.test(label)) throw Error('Invalid or duplicate filament name')
    files[file] = groups.size === 1 && options.combined ? options.combined : render(indices)
    const row = indices.map((i) => parts[i])
    if (row.some((p) => p.slot === 'frame')) guide.push('Skeleton plate · ' + file)
    guide.push(
      label + ' (' + row.length + (row.length === 1 ? ' piece)' : ' pieces)'),
      row.map((p) => p.key).join(', '),
      ''
    )
  }
  guide.push(
    printGuide(
      parts.some((p) => p.slot === 'frame'),
      format
    ),
    '',
    ...(options.instructions ?? [])
  )
  files['Print guide.txt'] = strToU8(guide.join('\n'))
  return zipSync(files, { level: format === '3mf' ? 0 : 4, mtime: new Date(2020, 0, 1) })
}

export async function pack(parts: PrintPiece[], format: string, _base: string, design: string) {
  if (format === 'zip') return kitArchive(parts, 'stl', design)
  const { render } = await plates(parts, format)
  return render()
}
