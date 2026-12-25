// Pure data contract shared by the Worker and browser. Never accept remote geometry or URLs.
import { checkShape, type Shape } from './shapes.ts'
export const labels = {
  head: 'Helmet',
  chest: 'Chest',
  chest_back: 'Back',
  upper_arm: 'Shoulders',
  forearm: 'Gauntlets',
  hand: 'Hands',
  pelvis: 'Hips',
  thigh: 'Thighs',
  shin: 'Shins',
  foot: 'Boots',
}
export type Site = keyof typeof labels
export const sites = Object.keys(labels) as Site[]
export const pairs: Site[] = ['upper_arm', 'forearm', 'thigh', 'shin', 'foot', 'hand']
export const sides = ['Both', 'Left', 'Right'] as const
export type Side = (typeof sides)[number]
export const colors = ['Armor', 'Frame', 'Visor', 'Boots & hips']
export const steps = [
  [14, 16, 18],
  [14, 16, 18],
  [15, 17, 18],
  [20, 85],
]
export const defaults = [16, 16, 17, 20]
export interface Robot {
  id: string
  name: string
  revision: number
  pieces: number
  slots?: Design['slots']
  defaults?: Record<string, Omit<Style, 'kit'>>
  checks: Record<'left' | 'right', { gap: number; poses: number }>
  colors: string[]
  filaments: Record<string, string>
  plates: { name: string; color: string; keys: string[] }[]
  files: Record<string, string>
  physical: null | { files: Record<string, string>; evidence: string }
}
export interface Catalog {
  robots: Robot[]
  frame: string[]
  version: number
}
export const profiles = ['round', 'square', 'hex', 'octagon'] as const
export const caps = ['wrench', 'cannon', 'accelerator'] as const
// Radial dimensions in printed mm. A short ring and a flared collar
// share a maximum outside radius of 12.4 mm, measured to the flats.
export const collarBase = 6.4
export const ringBase = 5.7
export const maxThickness = (index: number) => (index === 0 ? 3.4 : 6.7)
export interface Ring {
  profile: (typeof profiles)[number]
  height: number
  thickness: number
  flare?: number
  color?: string
}
export interface Jet {
  profile: Ring['profile']
  width: number
  bell: number
  length: number
}
export const defaultJet: Jet = { profile: 'round', width: 27.6, bell: 14.6, length: 22 }
export const jetIndex = -1
export interface Tool {
  jet?: Jet
  plugColor?: string
  cap: (typeof caps)[number]
  rings: Ring[]
  color?: string
}
export const examples: Record<Tool['cap'], Tool> = {
  wrench: {
    cap: 'wrench',
    rings: [
      { profile: 'octagon', height: 19.5, thickness: 2.2 },
      { profile: 'round', height: 2, thickness: 1.7, color: '#29424b' },
      { profile: 'hex', height: 4, thickness: 3.1 },
      { profile: 'round', height: 2.5, thickness: 2.2, color: '#33f4ec' },
    ],
  },
  accelerator: {
    cap: 'accelerator',
    jet: { profile: 'round', width: 24, bell: 14, length: 28 },
    color: '#355067',
    plugColor: '#32e4ee',
    rings: [
      { profile: 'octagon', height: 19, thickness: 2.8, flare: 4.8 },
      { profile: 'round', height: 2.5, thickness: 3.2, color: '#32e4ee' },
      { profile: 'round', height: 4, thickness: 6.1, color: '#bd6439' },
      { profile: 'round', height: 2.5, thickness: 3.2, color: '#32e4ee' },
    ],
  },
  cannon: {
    cap: 'cannon',
    jet: { ...defaultJet },
    rings: [
      { profile: 'square', height: 19, thickness: 2.5, flare: 6 },
      { profile: 'round', height: 3, thickness: 1.7, color: '#29424b' },
      { profile: 'octagon', height: 3.5, thickness: 6.7 },
      { profile: 'round', height: 2.5, thickness: 2, color: '#29424b' },
    ],
  },
}
function checkTool(tool: Tool) {
  keys(tool, ['rings', 'cap', 'jet', 'color', 'plugColor'])
  if (
    !caps.includes(tool.cap) ||
    !Array.isArray(tool.rings) ||
    tool.rings.length < 2 ||
    tool.rings.length > 5
  )
    throw Error('Choose a cap and 2–5 rings')
  if (tool.color !== undefined) color(tool.color)
  if (tool.plugColor !== undefined) {
    if (tool.cap === 'wrench') throw Error('A wrench has no face plug')
    color(tool.plugColor)
  }
  if (tool.jet !== undefined) {
    const jet = tool.jet
    keys(jet, ['profile', 'width', 'bell', 'length'])
    if (tool.cap === 'wrench' || !profiles.includes(jet.profile))
      throw Error('Choose a cannon or accelerator profile')
    for (const [key, lo, hi] of [
      ['width', 20, 30],
      ['bell', 8, 22],
      ['length', 16, 29],
    ] as const) {
      const value = jet[key]
      if (typeof value !== 'number' || !Number.isInteger(value * 10) || value < lo || value > hi)
        throw Error('Cap ' + key + ' must be ' + lo + '–' + hi + ' mm in tenths')
    }
    if (jet.width * 10 - jet.bell * 10 < 80) throw Error('Leave 4 mm per side for the cowl and gap')
  }
  let total = 0
  for (const [i, r] of tool.rings.entries()) {
    keys(r, ['profile', 'height', 'thickness', 'color', 'flare'])
    if (!profiles.includes(r.profile)) throw Error('Unknown ring profile')
    if (r.color !== undefined) color(r.color)
    for (const [n, min, max] of [
      [r.height, i ? 2 : 19, i ? 9 : 26],
      [r.thickness, 1.6, maxThickness(i)],
    ]) {
      if (typeof n !== 'number' || !Number.isInteger(n * 10) || n < min || n > max)
        throw Error('Ring ' + (i + 1) + ' needs ' + min + '–' + max + ' mm in tenths')
    }
    if (
      r.flare !== undefined &&
      (i !== 0 ||
        typeof r.flare !== 'number' ||
        !Number.isInteger(r.flare * 10) ||
        r.flare < r.thickness ||
        r.flare > 6)
    )
      throw Error('Only the elbow collar can flare, from its wall thickness up to 6 mm in tenths')
    total += Math.round(r.height * 10)
  }
  if (total !== 280) throw Error('Ring heights must total 28 mm')
}
export function toolKeys(tool: Tool, slot: string) {
  const side = slot.endsWith('L') ? '_left' : '_right'
  const keys = tool.rings.map((_, i) => 'ring_' + (i + 1) + side)
  if (tool.cap !== 'wrench') keys.push('bell_plug' + side)
  return [...keys, 'cap_' + tool.cap + side]
}
export function covered(d: Design, slot: string) {
  return slot.startsWith('hand') && !!d.slots['forearm' + slot.at(-1)].tool
}
export interface Style {
  wrist?: 'wrench'
  tool?: Tool
  kit: string
  shape?: Shape
  profile?: number[]
  color?: string
}
export interface Design {
  version: 1
  base: string
  colors: string[]
  slots: Record<string, Style>
}
export const slotNames = (site: Site, side: Side = 'Both') =>
  pairs.includes(site) ? (side === 'Both' ? ['L', 'R'] : [side[0]]).map((s) => site + s) : [site]
export const slots = sites.flatMap((s) => slotNames(s))
export function fresh(robot: Robot): Design {
  return {
    version: 1,
    base: robot.id,
    colors: robot.colors.slice(),
    slots: robot.slots
      ? structuredClone(robot.slots)
      : Object.fromEntries(
          slots.map((key) => [key, { kit: robot.id, ...structuredClone(robot.defaults?.[key]) }])
        ),
  }
}
function keys(obj: unknown, allowed: string[]) {
  if (
    !obj ||
    typeof obj !== 'object' ||
    Array.isArray(obj) ||
    Object.keys(obj).some((k) => !allowed.includes(k))
  )
    throw Error('Unexpected design field')
}
function color(c: unknown) {
  if (typeof c !== 'string' || !/^#[a-f0-9]{6}$/i.test(c)) throw Error('Choose a six-digit hex color')
}
export function validate(d: Design, catalog: Catalog) {
  keys(d, ['version', 'base', 'colors', 'slots'])
  const known = (id: string) => catalog.robots.some((r) => r.id === id)
  if (d.version !== 1 || !known(d.base) || !Array.isArray(d.colors) || d.colors.length !== 4)
    throw Error('Unknown design or palette')
  d.colors.forEach(color)
  keys(d.slots, slots)
  // Earlier v1 drafts grouped the back with the chest and hands with the frame.
  if (!('chest_back' in d.slots) && !('handL' in d.slots) && !('handR' in d.slots) && d.slots.chest) {
    d.slots.chest_back = structuredClone(d.slots.chest)
    d.slots.handL = { kit: d.base }
    d.slots.handR = { kit: d.base }
  }
  for (const key of slots) {
    const part = d.slots[key]
    keys(part, ['kit', 'profile', 'color', 'shape', 'tool', 'wrist'])
    if (
      part.wrist !== undefined &&
      (part.wrist !== 'wrench' || !key.startsWith('hand') || part.shape !== undefined)
    )
      throw Error('A wrist wrench replaces a hand')
    if (part.tool !== undefined) {
      if (!key.startsWith('forearm') || part.profile !== undefined || part.shape !== undefined)
        throw Error('Tools replace forearm sleeves')
      checkTool(part.tool)
    }
    if (part.shape !== undefined) {
      if (part.profile !== undefined) throw Error('Choose either an outline or a preset cuff')
      checkShape(key.replace(/[LR]$/, '') as Site, part.shape)
    }
    if (!catalog.robots.some((r) => r.id === part.kit && !r.slots)) throw Error('Unknown armor for ' + key)
    if (part.color !== undefined) color(part.color)
    if (part.profile !== undefined) {
      if (
        !key.startsWith('forearm') ||
        !Array.isArray(part.profile) ||
        part.profile.length !== 4 ||
        steps.some((values, i) => !values.includes(part.profile![i]))
      )
        throw Error(
          'Unsupported profile. Use wrist and middle 14/16/18 mm, elbow 15/17/18 mm, roundness 20/85.'
        )
    }
  }
  return d
}
export type Edit = {
  wrist?: 'wrench'
  tool?: Tool
  shape?: Shape
  refine?: boolean
  part: Site
  side?: Side
  kit?: string
  profile?: number[]
  color?: string | null
}
export function change(current: Design, catalog: Catalog, edits: Edit[], palette?: string[]) {
  if (!Array.isArray(edits) || edits.length > 24 || (!edits.length && !palette))
    throw Error('Send 1–24 edits or a palette')
  const next = structuredClone(current)
  if (palette !== undefined) next.colors = palette.slice()
  for (const edit of edits) {
    keys(edit, ['part', 'side', 'kit', 'profile', 'color', 'shape', 'refine', 'tool', 'wrist'])
    if (!sites.includes(edit.part) || !sides.includes(edit.side ?? 'Both'))
      throw Error('Unknown part or side')
    if (edit.side && edit.side !== 'Both' && !pairs.includes(edit.part))
      throw Error(edit.part + ' is centered')
    if ([edit.shape, edit.profile, edit.kit, edit.tool, edit.wrist].filter((v) => v !== undefined).length > 1)
      throw Error('Choose one geometry source')
    if (edit.refine && !edit.shape) throw Error('Missing shape to refine')
    for (const k of slotNames(edit.part, edit.side)) {
      const p = next.slots[k]
      if (covered(next, k)) throw Error('Replace the tool gauntlet before editing the hand')
      if (edit.wrist !== undefined) {
        p.wrist = edit.wrist
        delete p.shape
      } else if (edit.kit !== undefined || edit.shape !== undefined) delete p.wrist
      if (edit.tool !== undefined) {
        p.tool = structuredClone(edit.tool)
        delete p.profile
        delete p.shape
      } else if (edit.kit !== undefined || edit.profile !== undefined || edit.shape !== undefined)
        delete p.tool
      if (edit.kit !== undefined) {
        const preset = catalog.robots.find((r) => r.id === edit.kit)?.slots?.[k]
        delete p.profile
        delete p.shape
        if (preset) Object.assign(p, structuredClone(preset))
        else p.kit = edit.kit
      }
      if (edit.profile !== undefined) {
        p.profile = edit.profile
        delete p.shape
      }
      if (edit.shape !== undefined) {
        checkShape(edit.part, edit.shape)
        if (edit.refine && !p.shape) throw Error('Build a new shape for ' + k + ' before refining it')
        const prev = edit.refine ? p.shape : undefined
        p.shape = { ...prev, ...edit.shape, dimensions: { ...prev?.dimensions, ...edit.shape.dimensions } }
        if (edit.shape.calf) p.shape.calf = { ...prev?.calf, ...edit.shape.calf }
        delete p.profile
      }
      if (edit.color === null) delete p.color
      else if (edit.color !== undefined) p.color = edit.color
    }
  }
  return validate(next, catalog)
}
export function assertRevision(expected: number, current: number) {
  if (expected !== current) throw Error('Design changed. Read revision ' + current + ' before editing again.')
}
export const paint = (d: Design, slot: string, trim = false) =>
  trim
    ? d.colors[2]
    : (d.slots[slot].color ??
      d.colors[slot.startsWith('hand') ? 1 : slot.startsWith('foot') || slot === 'pelvis' ? 3 : 0])
export const confirmed = (r: Robot) =>
  Boolean(
    r.physical?.evidence?.trim() &&
    ['3mf', 'stl'].every((k) => r.files[k] && r.physical?.files[k] === r.files[k])
  )
