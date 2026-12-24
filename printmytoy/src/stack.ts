import { defaultJet, type Jet, collarBase, ringBase, maxThickness, type Ring, type Tool } from './design.ts'

// The core is fixed. A taller ring borrows height from its neighbors, starting
// at the elbow collar. Work in tenths so edits always close exactly at the cap.
export function resize(rings: Ring[], index: number, height: number) {
  height = Math.min(index ? 9 : 26, Math.max(index ? 2 : 19, height))
  const rows = structuredClone(rings)
  let delta = Math.round(height * 10) - Math.round(rows[index].height * 10)
  for (const [i, row] of rows.entries()) {
    if (i === index) continue
    const old = Math.round(row.height * 10)
    const next = Math.max(i ? 20 : 190, Math.min(i ? 90 : 260, old - delta))
    delta += next - old
    row.height = next / 10
  }
  rows[index].height = (Math.round(height * 10) - delta) / 10
  return rows
}
export function insert(tool: Tool) {
  const rows = [...tool.rings, { height: 0, thickness: 2, profile: 'round' } as Ring]
  return resize(rows, rows.length - 1, 2)
}
export function remove(tool: Tool, index: number) {
  const rows = tool.rings.slice()
  const [old] = rows.splice(index, 1)
  rows[0] = { ...rows[0], height: Math.round((old.height + rows[0].height) * 10) / 10 }
  return rows
}

// A drag grows one ring at the expense of its neighbors. Exhaust the side
// being pushed first, then let the opposite edge of the growing ring move.
// Only a direct pull on the elbow collar must stop at its grip on the bone.
export type RingLimit = 'elbow' | 'core' | 'height' | 'thickness' | 'straight' | 'flare' | 'jet'
export type RingAdjustment = {
  jet?: Jet
  rings: Ring[]
  applied: number
  limit?: RingLimit
  borrowed?: boolean
  bone: boolean
}

export function slideSeam(rings: Ring[], seam: number, delta: number, pullingCollar = false): RingAdjustment {
  const rows = rings.map((r) => ({ ...r }))
  const step = delta > 0 ? 1 : -1
  const receiver = step > 0 ? seam : seam + 1
  const requested = Math.round(Math.abs(delta) * 10)
  let remaining = requested
  function takeFrom(direction: number) {
    for (let i = receiver + direction; i >= 0 && i < rows.length && remaining; i += direction) {
      const height = Math.round(rows[i].height * 10)
      const take = Math.min(remaining, height - (i ? 20 : 190))
      rows[i].height = (height - take) / 10
      remaining -= take
    }
  }
  takeFrom(step)
  const atElbow = seam === 0 && step < 0
  const unmet = remaining
  if (!(atElbow && pullingCollar)) takeFrom(-step)
  const added = requested - remaining
  rows[receiver].height = (Math.round(rows[receiver].height * 10) + added) / 10
  return {
    rings: rows,
    applied: (step * added) / 10,
    borrowed: remaining < unmet,
    bone: atElbow && unmet > 0,
    limit: remaining ? (atElbow ? 'elbow' : 'height') : undefined,
  }
}

export function flareCollar(rings: Ring[], delta: number): RingAdjustment {
  const collar = { ...rings[0] }
  const previous = Math.round(10 * (collar.flare ?? collar.thickness))
  const requested = previous + Math.round(delta * 10)
  const min = Math.round(10 * collar.thickness)
  const width = Math.min(60, Math.max(min, requested))
  if (width === min) delete collar.flare
  else collar.flare = width / 10
  return {
    rings: [collar, ...rings.slice(1)],
    applied: (width - previous) / 10,
    bone: false,
    limit: requested < min ? 'straight' : requested > 60 ? 'flare' : undefined,
  }
}

export function thicken(rings: Ring[], index: number, delta: number, snap = false): RingAdjustment {
  const previous = Math.round(rings[index].thickness * 10)
  const requested = previous + Math.round(delta * 10)
  const max = Math.round(10 * maxThickness(index))
  let thickness = Math.min(max, Math.max(16, requested))
  // Match the outside faces, accounting for the smaller core at the wrist.
  // Shift-drag and keyboard edits retain every tenth of a millimetre.
  if (index && snap && requested === thickness) {
    const collar = rings[0]
    const match = Math.round(10 * (collarBase + (collar.flare ?? collar.thickness) - ringBase))
    if (Math.abs(match - requested) <= 2) thickness = match
  }
  const changed = { ...rings[index], thickness: thickness / 10 }
  if (changed.flare !== undefined && changed.flare <= changed.thickness) delete changed.flare
  return {
    rings: rings.map((row, i) => (i === index ? changed : row)),
    applied: (thickness - previous) / 10,
    bone: requested < 16,
    limit: requested < 16 ? 'core' : requested > max ? 'thickness' : undefined,
  }
}

// geometry/tools.py builds rings in forearm coordinates, at 1.5 units per mm.
// The wrist ends at -35.5 with 0.3 mm clearance to the cap.
export function ringFrames(rings: Ring[]) {
  let top = -35.5 + (28 + 0.3) * 1.5
  return rings.map(({ height, thickness, flare }, i) => {
    const length = 1.5 * height
    const radius = 1.5 * ((i ? ringBase : collarBase) + thickness)
    const frame = { top, length, radius, rim: flare ? 1.5 * (collarBase + flare) : radius }
    top -= length
    return frame
  })
}

export type JetAxis = 'width' | 'length' | 'bell'
export function resizeJet(tool: Tool, axis: JetAxis, delta: number): RingAdjustment {
  const jet = { ...(tool.jet ?? defaultJet) }
  const previous = Math.round(10 * jet[axis])
  const requested = previous + Math.round(10 * delta)
  const [min, max] = { width: [200, 300], length: [160, 290], bell: [80, 220] }[axis]
  const value = Math.max(min, Math.min(max, requested))
  jet[axis] = value / 10
  // Let either rim move the other at the clearance limit.
  if (jet.width * 10 - jet.bell * 10 < 80) {
    if (axis === 'bell') jet.width = (value + 80) / 10
    else jet.bell = (value - 80) / 10
  }
  return {
    jet,
    rings: tool.rings,
    applied: (value - previous) / 10,
    limit: requested === value ? undefined : 'jet',
    bone: false,
  }
}
