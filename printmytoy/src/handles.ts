import { defaultJet, jetIndex, type Design, type Tool } from './design'
import {
  flareCollar,
  ringFrames,
  slideSeam,
  thicken,
  resizeJet,
  type JetAxis,
  type RingAdjustment,
  type RingLimit,
} from './stack'

type Point = { x: number; y: number }
type Axis = 'seam' | 'wall' | 'flare' | JetAxis
type Frame = {
  along: Point
  across: Point
  axialScale: number
  radialScale: number
  center: Point
}
type Target = { slot: string; index: number; seam: number; axis?: Axis; rim?: boolean; bell?: boolean }
type Grab = Target &
  Frame & {
    start: Point
    id: number
    original: Tool
    tool: Tool
    moved: boolean
    requested: number
    limit?: RingLimit
    borrowed?: boolean
    bone?: boolean
  }
const dot = (a: Point, b: Point) => a.x * b.x + a.y * b.y
const difference = (a: Point, b: Point) => ({ x: a.x - b.x, y: a.y - b.y })
const pointer = (e: PointerEvent) => ({ x: e.clientX, y: e.clientY })
const cursor = (v: Point) => {
  const angle = Math.round((Math.atan2(v.y, v.x) * 4) / Math.PI)
  return ['ew', 'nwse', 'ns', 'nesw'][(angle + 4) % 4] + '-resize'
}

function adjust(tool: Tool, target: Target, amount: number, snap = false): RingAdjustment {
  if (target.axis === 'width' || target.axis === 'length' || target.axis === 'bell')
    return resizeJet(tool, target.axis, amount)
  if (target.axis === 'seam') return slideSeam(tool.rings, target.seam, amount, target.index === 0)
  if (target.axis === 'flare') return flareCollar(tool.rings, amount)
  return thicken(tool.rings, target.index, amount, snap)
}
function adjusted(tool: Tool, result: RingAdjustment): Tool {
  return result.jet ? { ...tool, jet: result.jet } : { ...tool, rings: result.rings }
}
function changed(a: Tool, b: Tool) {
  const from = a.jet ?? defaultJet,
    to = b.jet ?? defaultJet
  if (from.width !== to.width || from.length !== to.length || from.bell !== to.bell) return true
  return a.rings.some(
    (r, i) =>
      r.height !== b.rings[i].height ||
      r.thickness !== b.rings[i].thickness ||
      (r.flare ?? r.thickness) !== (b.rings[i].flare ?? b.rings[i].thickness)
  )
}
export function ringHandles(
  host: HTMLElement,
  pick: (slot: string, index: number) => void,
  preview: (slot: string, tool?: Tool) => void,
  finish: (slot: string, tool: Tool) => void,
  reveal: (slot: string) => void
) {
  const layer = document.createElement('div')
  layer.className = 'ring-handles'
  layer.hidden = true
  const hint = document.createElement('div')
  hint.className = 'ring-hint'
  const zoom = document.createElement('button')
  zoom.onclick = () => document.getElementById('focus')!.click()
  const help = document.createElement('span')
  hint.append(zoom, help)
  layer.append(hint)
  host.append(layer)
  const buttons = new Map<string, HTMLButtonElement>()
  const axes = new Map<string, Frame>()
  let design: Design | undefined,
    grab: Grab | undefined,
    selected = '',
    ring = 0,
    busy = false

  function cancel() {
    if (!grab) return
    const { slot } = grab
    grab = undefined
    preview(slot)
  }
  window.addEventListener('blur', cancel)
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') cancel()
  })
  // Both the mesh and the floating grips use this capture path. Moving off
  // the original target never hands an in-progress drag over to orbit.
  function begin(e: PointerEvent, target: Target) {
    if (grab || busy || !e.isPrimary || e.button !== 0) return
    const { slot, index } = target
    const previousFrame = axes.get(slot)
    pick(slot, index)
    const frame = previousFrame ?? axes.get(slot),
      original = design?.slots[slot].tool
    if (!frame || !original) return
    e.preventDefault()
    host.setPointerCapture(e.pointerId)
    grab = {
      ...frame,
      ...target,
      original,
      tool: original,
      start: pointer(e),
      id: e.pointerId,
      moved: false,
      requested: 0,
    }
    if (target.axis === 'bell') grab.across = { x: -frame.across.x, y: -frame.across.y }
    if (!target.axis) {
      const rect = host.getBoundingClientRect()
      const offset = difference({ x: e.clientX - rect.left, y: e.clientY - rect.top }, grab.center)
      if (dot(offset, frame.across) < -4) grab.across = { x: -frame.across.x, y: -frame.across.y }
    }
  }
  function move(e: PointerEvent) {
    if (!grab || grab.id !== e.pointerId) return
    const distance = difference(pointer(e), grab.start)
    if (!distance.x && !distance.y) return
    if (!grab.moved && Math.hypot(distance.x, distance.y) < 2) return
    grab.start = pointer(e)
    grab.moved = true
    const axial = dot(distance, grab.along),
      radial = dot(distance, grab.across)
    const lengthwise = Math.abs(axial) >= Math.abs(radial)
    if (grab.index === jetIndex) grab.axis ??= lengthwise ? 'length' : grab.bell ? 'bell' : 'width'
    else grab.axis ??= lengthwise ? 'seam' : grab.rim ? 'flare' : 'wall'
    const { original, slot, axis } = grab
    const motion =
      axis === 'seam' || axis === 'length'
        ? axial / grab.axialScale
        : (radial / grab.radialScale) * (axis === 'width' || axis === 'bell' ? 2 : 1)
    // Keep fractional motion, but discard overshoot at a stop. Reversing
    // direction immediately moves the part, even after a long drag.
    grab.requested += motion * (e.shiftKey ? 0.2 : 1)
    const result = adjust(original, grab, grab.requested, !e.shiftKey)
    if (result.limit) grab.requested = result.applied
    if (result.bone && !grab.bone) reveal(slot)
    grab.bone = result.bone
    grab.limit = result.limit
    grab.borrowed = result.borrowed
    grab.tool = adjusted(original, result)
    preview(slot, grab.tool)
  }
  host.addEventListener('pointermove', move)
  host.addEventListener('pointerup', (e) => {
    if (!grab || grab.id !== e.pointerId) return
    move(e)
    const { original, tool, slot } = grab
    grab = undefined
    if (changed(tool, original)) finish(slot, tool)
    else preview(slot)
  })
  for (const name of ['pointercancel', 'lostpointercapture'] as const)
    host.addEventListener(name, (e) => {
      if (e.pointerId === grab?.id && (e.type === 'pointercancel' || e.target === host)) cancel()
    })

  function grip(key: string, target: Target, position: Point, axis: Point, label: string, active: boolean) {
    let b = buttons.get(key)
    if (!b) {
      b = document.createElement('button')
      b.className = 'ring-grip ' + target.axis
      layer.append(b)
      buttons.set(key, b)
    }
    b.hidden = false
    b.style.left = position.x + 'px'
    b.style.top = position.y + 'px'
    b.style.rotate = Math.atan2(axis.y, axis.x) + 'rad'
    b.style.cursor = busy ? 'progress' : cursor(axis)
    b.classList.toggle('active', active)
    b.setAttribute('aria-label', label)
    b.setAttribute('aria-disabled', String(busy))
    b.onpointerdown = (e) => begin(e, target)
    b.onclick = (e) => {
      if (!busy && !e.detail) pick(target.slot, target.index)
    }
    b.onkeydown = (e) => {
      const directions: Record<string, Point> = {
        ArrowDown: { x: 0, y: 1 },
        ArrowUp: { x: 0, y: -1 },
        ArrowLeft: { x: -1, y: 0 },
        ArrowRight: { x: 1, y: 0 },
      }
      const v = directions[e.key]
      if (!v) return
      e.preventDefault()
      if (busy || grab || e.repeat) return
      const { slot, index } = target
      const tool = design!.slots[slot].tool!
      const amount = Math.sign(dot(v, axis) || v.y || v.x) / 10
      const result = adjust(tool, target, amount)
      pick(slot, index)
      if (result.bone) reveal(slot)
      const next = adjusted(tool, result)
      if (changed(next, tool)) finish(slot, next)
    }
  }

  function draw(
    w: number,
    h: number,
    project: (slot: string, y: number) => Point & { depth: number },
    focus: string,
    visible: boolean,
    pixelsPerUnit: number
  ) {
    axes.clear()
    layer.hidden = !design || !visible
    if (!design || !visible) return
    const unused = new Set(buttons.keys())
    layer.classList.toggle('dragging', !!grab?.moved)
    layer.classList.toggle('busy', busy)
    layer.classList.toggle('limited', !!grab?.limit)
    hint.hidden = busy
    zoom.textContent = focus ? 'Full robot' : 'Zoom to arm'
    help.textContent = 'Drag seams to resize · Pull the orange grip to flare'
    const arms = ['forearmL', 'forearmR']
      .filter((s) => design!.slots[s].tool && (!focus || focus === s))
      .sort((a, b) => project(a, -19).x - project(b, -19).x)
    let matched = false
    for (const [order, slot] of arms.entries()) {
      const current = grab?.slot === slot ? grab : undefined
      const tool = current?.tool ?? design.slots[slot].tool!
      const frames = ringFrames(tool.rings)
      const start = project(slot, frames[0].top),
        end = project(slot, -35.05)
      const center = project(slot, -19)
      const line = difference(end, start)
      const length = Math.hypot(line.x, line.y)
      const along = length > 1 ? { x: line.x / length, y: line.y / length } : { x: 0, y: 1 }
      const outward = arms.length === 2 ? order * 2 - 1 : center.x < w / 2 ? -1 : 1
      const sign = outward * (along.y < 0 ? -1 : 1)
      const across = { x: sign * along.y, y: -sign * along.x }
      const tilt = (end.depth - start.depth) / 42
      axes.set(slot, {
        along,
        across,
        center,
        axialScale: Math.max(length / 28, 2),
        radialScale: Math.max(pixelsPerUnit * 1.5, 3),
      })
      // Keep the other arm's axes for direct picking, but only show active grips.
      if (selected && selected !== slot) continue
      const side = slot.endsWith('L') ? 'Left' : 'Right'
      const selectedIndex = Math.min(ring, frames.length - 1)
      if (selectedIndex === jetIndex && tool.cap === 'wrench') continue
      const index = current?.index ?? (tool.cap !== 'wrench' ? selectedIndex : Math.max(0, selectedIndex))
      if (index === jetIndex && tool.cap !== 'wrench') {
        const jet = tool.jet ?? defaultJet
        const face = project(slot, -35.5 - jet.length * 1.5)
        const radius = jet.width * 0.75 * pixelsPerUnit
        const bell = jet.bell * 0.75 * pixelsPerUnit
        const accelerator = tool.cap === 'accelerator'
        const labels = accelerator
          ? { width: 'Coil width', length: 'Accelerator length', bell: 'Core width' }
          : { width: 'Cowl width', length: 'Cannon length', bell: 'Bell width' }
        function jetGrip(axis: JetAxis, radial: number, axial: number, direction: Point) {
          unused.delete(slot + axis)
          const pos = {
            x: face.x + across.x * radial + along.x * axial,
            y: face.y + across.y * radial + along.y * axial,
          }
          const label = labels[axis] + ', ' + jet[axis] + ' mm'
          grip(
            slot + axis,
            { slot, index, seam: 0, axis },
            pos,
            direction,
            side + ' ' + label,
            current?.axis === axis
          )
          if (current?.axis === axis) help.textContent = label
        }
        zoom.textContent = focus ? 'Full robot' : accelerator ? 'Zoom to accelerator' : 'Zoom to cannon'
        help.textContent = accelerator
          ? 'Orange adjusts the core · Drag the outer grips to shape the coils'
          : 'Orange adjusts the bell · Drag the outer grips to shape the cowl'
        jetGrip('width', radius + 20, 0, across)
        jetGrip('bell', -Math.max(24, bell), 0, { x: -across.x, y: -across.y })
        jetGrip('length', 0, Math.max(34, Math.abs(tilt) * radius + 19), along)
        continue
      }
      const row = frames[Math.max(0, index)]
      // Space the grips across the front arc of each joint, never along
      // the stack. Their longitudinal position is the actual moving seam.
      const count = frames.length - 1
      for (let i = 0; i < count; i++) {
        const frame = frames[i + 1],
          p = project(slot, frame.top)
        const r = Math.min(frame.radius, frames[i].rim) * pixelsPerUnit
        const lane = i - (count - 1) / 2
        const offset = lane * Math.max(22, Math.min(48, (1.35 * r) / Math.max(1, count - 1)))
        const depth = Math.sqrt(Math.max(0, r * r - offset * offset)) * tilt
        const point = {
          x: p.x + offset * across.x + depth * along.x,
          y: p.y + offset * across.y + depth * along.y,
        }
        const active = current?.axis === 'seam' && current.seam === i
        unused.delete(slot + i)
        grip(
          slot + i,
          { slot, index: i + 1, seam: i, axis: 'seam' },
          point,
          along,
          side +
            ' seam between ' +
            tool.rings[i].profile +
            ' and ' +
            tool.rings[i + 1].profile +
            ' rings, ' +
            tool.rings[i].height +
            ' and ' +
            tool.rings[i + 1].height +
            ' mm',
          active
        )
        if (active)
          help.textContent =
            tool.rings[i].height.toFixed(1) + ' mm  /  ' + tool.rings[i + 1].height.toFixed(1) + ' mm'
      }
      const p = project(slot, row.top - (index ? row.length / 2 : 8))
      const radius = Math.max(row.radius * pixelsPerUnit, (count - 1) * 11) + 17
      const edge = { x: p.x + across.x * radius, y: p.y + across.y * radius }
      unused.delete(slot + 'wall')
      grip(
        slot + 'wall',
        { slot, index, seam: 0, axis: 'wall' },
        edge,
        across,
        side + ' ' + tool.rings[index].profile + ' ring thickness, ' + tool.rings[index].thickness + ' mm',
        current?.axis === 'wall'
      )
      if (!index) {
        const end = project(slot, row.top - row.length + 2.25)
        const extent = Math.max(row.rim * pixelsPerUnit, (count - 1) * 11) + 20
        const pos = { x: end.x + across.x * extent, y: end.y + across.y * extent }
        // Give the two grips separate hit areas on small displays.
        const gap = Math.max(0, 36 - dot(difference(pos, edge), along))
        pos.x += along.x * gap
        pos.y += along.y * gap
        const rim = tool.rings[0].flare ?? tool.rings[0].thickness
        unused.delete(slot + 'flare')
        grip(
          slot + 'flare',
          { slot, index: 0, seam: 0, axis: 'flare' },
          pos,
          across,
          side + ' collar flare, ' + rim + ' mm',
          current?.axis === 'flare'
        )
        if (current?.axis === 'flare') help.textContent = 'Rim · ' + rim.toFixed(1) + ' mm'
      }
      if (current?.axis === 'wall') {
        matched = current.moved && index > 0 && Math.abs(row.radius - frames[0].rim) < 1e-6
        help.textContent = tool.rings[index].thickness.toFixed(1) + ' mm thick'
      }
    }
    if (matched) {
      help.textContent = 'Matches collar width'
    } else if (grab?.limit) {
      help.textContent = {
        core: 'The wall needs clearance around the bone',
        elbow: 'The collar needs to grip the forearm',
        height: 'No spare height left in the stack',
        thickness: 'Maximum wall thickness reached',
        straight: 'Straight collar',
        flare: 'Maximum flare reached',
        jet: 'Cap size limit reached',
      }[grab.limit]
    } else if (grab?.borrowed) help.textContent = 'Taking height from the other side'
    for (const key of unused) buttons.get(key)!.hidden = true
    layer.hidden =
      !arms.length ||
      (ring === jetIndex &&
        !arms.some((s) => (!selected || s === selected) && design!.slots[s].tool?.cap !== 'wrench'))
  }
  return {
    draw,
    cancel,
    get dragging() {
      return !!grab
    },
    surface(e: PointerEvent, slot: string, index: number, y: number, tool: Tool, radius: number) {
      if (index === jetIndex) {
        const jet = tool.jet ?? defaultJet
        begin(e, { slot, index, seam: 0, bell: radius <= 0.75 * jet.bell + 1 })
        return
      }
      const frame = ringFrames(tool.rings)[index]
      const nearest = y > frame.top - frame.length / 2 ? index - 1 : index
      begin(e, {
        slot,
        index,
        rim: !index && y < frame.top - frame.length + 10.5,
        seam: Math.min(tool.rings.length - 2, Math.max(0, nearest)),
      })
    },
    configure(d: Design | undefined, slot: string, index: number, pending: boolean) {
      cancel()
      busy = pending
      design = d
      selected = slot
      ring = index
    },
  }
}
