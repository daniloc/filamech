import { bounds, type Shape } from './shapes.ts'
import type { Site } from './design.ts'

const tenth = (n: number) => Math.round(n * 10) / 10
export function dimension(site: Site, shape: Shape, key: string, rear = false) {
  if (key === 'roundness') return shape.roundness ?? 75
  return (rear ? shape.calf?.[key] : undefined) ?? shape.dimensions?.[key] ?? bounds[site].fields[key][0]
}

// Coupled limits are evaluated in printed tenths, as in geometry.engine and armature.visor.
// Solid, overhang and motion checks still run on the generated mesh.
export function limits(site: Site, shape: Shape, key: string, rear = false) {
  const { fields, gap } = bounds[site]
  const value = (k: string, back = rear) => dimension(site, shape, k, back)
  if (key === 'roundness') {
    let hi = 100
    if (site === 'forearm') {
      const span = Math.min(
        ...Object.keys(fields)
          .filter((k) => !k.endsWith('Height'))
          .map((k) => value(k))
      )
      while (hi > 75 && Math.round(120 + (14 * (hi - 75)) / 25) > Math.round(10 * span)) hi--
    }
    return [0, hi]
  }
  let [, lo, hi] = fields[key]
  if (gap && key.endsWith('Height') && key !== 'visorHeight') {
    const heights = Object.keys(fields).filter((k) => k.endsWith('Height') && k !== 'visorHeight')
    const i = heights.indexOf(key)
    const panels = site === 'shin' && !rear && shape.calf?.[key] === undefined ? [false, true] : [rear]
    for (const back of panels) {
      if (i > 0) lo = Math.max(lo, tenth(value(heights[i - 1], back) + gap))
      if (i < heights.length - 1) hi = Math.min(hi, tenth(value(heights[i + 1], back) - gap))
    }
  }
  if (site === 'forearm' && !key.endsWith('Height')) {
    lo = Math.max(lo, Math.round(120 + (14 * Math.max(0, value('roundness') - 75)) / 25) / 10)
  }
  if (site === 'head') {
    const symbol = (shape.visor ?? 'Capsule') !== 'Capsule'
    const height = Math.round(value('visorHeight') * 10)
    if (key === 'visorWidth' && symbol) hi = Math.min(hi, 16)
    if (key === 'visorHeight') {
      hi = Math.min(hi, tenth(11.2 - 2 * Math.abs(value('visorOffset'))))
      if (symbol) lo = Math.max(4.6, Math.ceil((Math.round(value('visorStroke') * 10) * 5) / 2) / 10)
    }
    if (key === 'visorOffset') {
      hi = Math.min(hi, Math.floor((112 - height) / 2) / 10)
      lo = -hi
    }
    if (key === 'visorStroke' && symbol) hi = Math.min(hi, Math.floor((height * 2) / 5) / 10)
  }
  return [lo, hi]
}
export function setLens(shape: Shape, lens: NonNullable<Shape['visor']>) {
  shape.visor = lens
  if (lens === 'Capsule') return
  const d = (shape.dimensions ??= {})
  d.visorWidth = Math.min(16, dimension('head', shape, 'visorWidth'))
  d.visorHeight = Math.max(4.6, dimension('head', shape, 'visorHeight'))
  for (const key of ['visorOffset', 'visorStroke']) {
    const [lo, hi] = limits('head', shape, key)
    d[key] = Math.max(lo, Math.min(hi, dimension('head', shape, key)))
  }
}
