import specs from './profiles.json' with { type: 'json' }
import type { Site } from './design.ts'

export const surfaces = ['smooth', 'faceted'] as const
export const lenses = ['Capsule', 'X', 'Cross', 'T'] as const
export type Shape = {
  dimensions?: Record<string, number>
  surface?: (typeof surfaces)[number]
  roundness?: number
  creases?: string[]
  calf?: Record<string, number>
  visor?: (typeof lenses)[number]
}
interface Bounds {
  fields: Record<string, number[]>
  sections?: string[]
  gap?: number
  rows?: number[][]
  depth?: string
  symmetricLimit?: number | null
}
export const bounds: Record<Site, Bounds> = specs
export function describe(site: Site) {
  const b = bounds[site]
  return {
    part: site,
    units:
      'Printed mm in 0.1 increments. bulk and roundness are integer percentages. Omitted fields use defaults.',
    dimensions: Object.fromEntries(
      Object.entries(b.fields).map(([key, [value, min, max]]) => [key, { default: value, min, max }])
    ),
    ...(site !== 'hand' ? { surface: surfaces } : {}),
    ...(b.sections
      ? { roundness: '0 square to 100 round, default 75', creases: b.sections, minSectionGapMm: b.gap }
      : {}),
    ...(site === 'forearm'
      ? {
          fit: 'Above 75% roundness, each span must be at least 12 + 0.056 × (roundness − 75) mm, rounded to 0.1 mm.',
        }
      : {}),
    ...(site === 'head'
      ? {
          visor: lenses,
          fit: 'Height + twice absolute offset <= 11.2 mm. Symbols need width <= 16, height >= 4.6 and stroke <= 40% of height.',
        }
      : {}),
    ...(site === 'shin'
      ? {
          calf: 'Optional overrides of dimensions for the rear panel. Unspecified dimensions follow the front.',
        }
      : {}),
    ...(site === 'hand'
      ? { guard: 'Three spans and relief on the back of the fist. Wrist shaft and grip are fixed.' }
      : {}),
    constraints:
      'The generator protects sockets, fitting surfaces and print orientation. Combinations must also pass solid, wall, bed, support, assembly and joint checks.',
  }
}
export function checkShape(site: Site, shape: Shape) {
  const b = bounds[site]
  const allowed = [
    'dimensions',
    ...(site !== 'hand' ? ['surface'] : []),
    ...(b.sections ? ['creases', 'roundness'] : []),
    ...(site === 'head' ? ['visor'] : []),
    ...(site === 'shin' ? ['calf'] : []),
  ]
  if (
    !shape ||
    typeof shape !== 'object' ||
    Array.isArray(shape) ||
    !Object.keys(shape).length ||
    Object.keys(shape).some((k) => !allowed.includes(k))
  )
    throw Error('Unsupported shape field for ' + site + '. Call describe_armor.')
  if (shape.surface !== undefined && !surfaces.includes(shape.surface)) throw Error('Unknown surface')
  if (shape.visor !== undefined && !lenses.includes(shape.visor)) throw Error('Unknown visor')
  const round = shape.roundness
  if (round !== undefined && (!Number.isInteger(round) || round < 0 || round > 100))
    throw Error('Use 0–100 for roundness')
  if (
    shape.creases !== undefined &&
    (!Array.isArray(shape.creases) ||
      shape.creases.length > 3 ||
      shape.creases.some((k) => !b.sections?.includes(k)))
  )
    throw Error('Valid crease names: ' + b.sections?.join(', '))
  for (const d of [shape.dimensions, shape.calf]) {
    if (d === undefined) continue
    if (!d || typeof d !== 'object' || Array.isArray(d)) throw Error('Expected named dimensions')
    for (const [k, v] of Object.entries(d)) {
      if (!Object.hasOwn(b.fields, k))
        throw Error('Unknown dimension ' + site + '.' + k + '. Call describe_armor.')
      const [, lo, hi] = b.fields[k]
      if (!Number.isFinite(v) || v < lo || v > hi || !Number.isInteger(v * (k === 'bulk' ? 1 : 10)))
        throw Error(
          site +
            '.' +
            k +
            ' must be ' +
            lo +
            '–' +
            hi +
            (k === 'bulk' ? ' in whole percent' : ' mm in 0.1 steps')
        )
    }
  }
}
