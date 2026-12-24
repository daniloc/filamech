import { bounds, type Shape } from './shapes.ts'
import { dimension } from './limits.ts'
import type { Site, Style } from './design.ts'

const unit = 1.5 // viewer units per printed millimeter
const clamp = (v: number) => Math.min(1, Math.max(0, v))
const mix = (a: number, b: number, t: number) => a + t * (b - a)
const weight = (v: number, radius: number) => clamp(1 - Math.abs(v) / radius)

export function outlineOf(style: Style): Shape {
  if (style.shape) return style.shape
  if (!style.profile) return {}
  const [w, m, u, roundness] = style.profile
  return {
    roundness,
    dimensions: {
      wristWidth: w,
      wristDepth: w,
      middleWidth: m,
      middleDepth: m,
      upperWidth: u,
      upperDepth: u,
    },
  }
}

// Sample the same three control stations as the CAD loft. Move an independent
// copy of the worn vertices while the pointer is down. Only the CAD service
// can cut a new socket, change topology or create the printable surfaces.
function stations(site: Site, shape: Shape, back: boolean) {
  const spec = bounds[site]
  const keys = Object.keys(spec.fields)
  return spec.rows!.map(([y, l, r, b, f], i) => {
    const delta = (j: number) => {
      const key = keys[i * 3 + j]
      return unit * (dimension(site, shape, key, back) - spec.fields[key][0])
    }
    const x = delta(0),
      z = delta(1)
    const left = Math.min(x / 2, ((spec.symmetricLimit ?? Infinity) * unit) / 20)
    const rear = spec.depth === 'front' ? 0 : spec.depth === 'back' ? z : z / 2
    return [y + delta(2), l - left, r + x - left, b - rear, f + z - rear]
  })
}

export function morph(
  site: Site,
  piece: string,
  from: Shape,
  to: Shape,
  source: Float32Array,
  out: Float32Array
) {
  const rear = site === 'shin' && piece.includes('_back')
  const a = (key: string) => dimension(site, from, key, rear)
  const b = (key: string) => dimension(site, to, key, rear)
  const delta = (key: string) => unit * (b(key) - a(key))
  if (site === 'foot') {
    const t = a('bulk') / 100,
      dt = (b('bulk') - a('bulk')) / 100
    const toe = 23 + 5 * t,
      heel = 15.5 + 2 * t,
      outer = 11 + 4 * t
    const cut = [delta('heelBevel'), delta('toeBevel')]
    for (let i = 0; i < source.length; i += 3) {
      const x = source[i],
        y = source[i + 1],
        z = source[i + 2],
        end = x >= 0 ? toe : heel
      const bevel = cut[+(x >= 0)] * weight(end - Math.abs(x), 10) * weight(outer - z, 10)
      out[i] = x + dt * (x >= 0 ? 5 : -2) * clamp((Math.abs(x) - 8) / (end - 8)) - Math.sign(x) * bevel
      out[i + 1] = y + dt * 2 * clamp((x - 14) / 10) * clamp((y + 17) / 4)
      out[i + 2] = z + 4 * dt * clamp(z / outer) - bevel
    }
    return
  }
  if (site === 'hand') {
    const spans = ['wristWidth', 'knuckleWidth', 'tipWidth'].map((k) => b(k) / a(k))
    for (let i = 0; i < source.length; i += 3) {
      const x = source[i],
        y = source[i + 1],
        z = source[i + 2]
      const w = clamp((z - 8.3) / 1.0) * clamp((y + 13) / 1.4) * clamp((-y - 4) / 2)
      const ratio =
        y > -8.4
          ? mix(spans[0], spans[1], clamp((-y - 6) / 2.4))
          : mix(spans[1], spans[2], clamp((-y - 8.4) / 3.2))
      out[i] = x * mix(1, ratio, w)
      out[i + 1] = y
      out[i + 2] = z + delta('rise') * w * clamp((z - 9.3) / (unit * a('rise')))
    }
    return
  }
  const rows = stations(site, from, rear),
    dest = stations(site, to, rear)
  const round = (a('roundness') - b('roundness')) / 100
  const visor = piece === 'visor'
  const lens =
    site === 'head' && ['visorWidth', 'visorHeight', 'visorOffset', 'visorStroke'].some((k) => delta(k) !== 0)
  const cx = site === 'head' ? a('visorWidth') * 0.75 : 0,
    cy = site === 'head' ? a('visorHeight') * 0.75 : 0
  const mid = site === 'head' ? 10 + unit * a('visorOffset') : 0
  const stroke = lens ? delta('visorStroke') / 2 : 0
  for (let i = 0; i < source.length; i += 3) {
    const x = source[i],
      y = source[i + 1],
      z = source[i + 2]
    const j = +(y > rows[1][0]),
      lo = rows[j],
      hi = rows[j + 1]
    const t = clamp((y - lo[0]) / (hi[0] - lo[0]))
    const bound = (k: number) => mix(lo[k], hi[k], t)
    const diff = (k: number) => mix(dest[j][k], dest[j + 1][k], t) - bound(k)
    const edge = clamp(1 - Math.max(0, rows[0][0] - y, y - rows[2][0]) / 10)
    const left = bound(1),
      right = bound(2),
      back = bound(3),
      front = bound(4)
    const u = clamp((x - left) / (right - left)),
      v = clamp((z - back) / (front - back))
    const corner = round * edge * 0.3 * Math.pow(Math.min(Math.abs(2 * u - 1), Math.abs(2 * v - 1)), 2)
    let dx = edge * mix(diff(1), diff(2), u) + x * corner
    let dy = diff(0) * (site === 'head' && y > hi[0] ? 1 : edge)
    let dz = edge * mix(diff(3), diff(4), v) + (z - (front + back) / 2) * corner
    if (site === 'head') {
      const q = y - mid
      const local = visor
        ? 1
        : clamp((z - 4) / 5) * clamp(1 - (Math.abs(x) - cx) / 4) * clamp(1 - (Math.abs(q) - cy) / 5)
      const diagonal = from.visor === 'X'
      const sx = diagonal ? Math.sign(Math.abs(x) / cx - Math.abs(q) / cy) : 1
      const sy =
        from.visor === 'T'
          ? Math.sign(q - (cy - 0.75 * a('visorStroke')))
          : Math.sign(q) * (diagonal ? -sx : 1)
      dx = mix(
        dx,
        lens
          ? (x * delta('visorWidth')) / (2 * cx) + stroke * Math.sign(x) * sx * clamp(1 - Math.abs(x) / cx)
          : 0,
        local
      )
      dy = mix(
        dy,
        lens
          ? delta('visorOffset') +
              (q * delta('visorHeight')) / (2 * cy) +
              stroke * sy * clamp(1 - Math.abs(q) / cy)
          : 0,
        local
      )
    }
    out[i] = x + dx
    out[i + 1] = y + dy
    out[i + 2] = z + dz
  }
}
