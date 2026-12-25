import { withCheckedReplay } from './replay.ts'
import { checkedCache } from './checked.ts'
import { gunzipSync, strFromU8 } from 'fflate'
import { fresh, paint, slots, toolKeys, covered, type Design, type Catalog, type Robot } from './design.ts'
export type MeshData = [string, string, creaseHeights?: number[]]
export interface Piece {
  slot: string
  key: string
  color: string
  file: string
  print?: MeshData
  mesh: MeshData
  jetMoves?: string
}
interface Worn {
  key: string
  trim: boolean
  mesh: MeshData
  jetMoves?: string
}
const cache = new Map<string, Promise<any>>()
export function load<T>(name: string): Promise<T> {
  if (!cache.has(name))
    cache.set(
      name,
      fetch('/kits/' + name)
        .then(async (r) => {
          if (!r.ok) throw Error('Could not load ' + name)
          return JSON.parse(strFromU8(gunzipSync(new Uint8Array(await r.arrayBuffer()))))
        })
        .catch((e) => {
          cache.delete(name)
          throw e
        })
    )
  return cache.get(name)!
}
export function arrays([v, f]: MeshData) {
  function bytes(s: string): ArrayBuffer {
    if ('fromBase64' in Uint8Array && typeof Uint8Array.fromBase64 === 'function')
      return Uint8Array.fromBase64(s).buffer
    const raw = atob(s)
    const out = new Uint8Array(raw.length)
    for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i)
    return out.buffer
  }
  return { positions: new Float32Array(bytes(v)), indices: new Uint32Array(bytes(f)) }
}
export interface Proof {
  L: { gap: number; poses: number }
  R: { gap: number; poses: number }
}
interface Generated {
  preview: Record<string, Worn[]>
  prints: Record<string, MeshData[]>
  checks: Proof
}
const library = new Map<string, Generated>()
function recipe(d: Design) {
  return JSON.stringify(
    Object.fromEntries(
      slots.map((k) => {
        // Wrenches fit the standard wrist. Every sleeve is checked against that seat.
        const { color, wrist, ...spec } = d.slots[k]
        if (spec.tool)
          spec.tool = {
            cap: spec.tool.cap,
            jet: spec.tool.jet,
            rings: spec.tool.rings.map(({ color, ...r }) => r),
          }
        return [k, spec]
      })
    )
  )
}
// Persist only an accepted assembly. Never trust an imported code to supply
// meshes or a fit result. The cache is scoped to the recipe and bundle.
const version: string = import.meta.env?.VITE_CAD_VERSION ?? import.meta.url
export async function keepGeometry(d: Design, id: string) {
  const payload = recipe(d)
  const result = library.get(payload)
  await checkedCache(id, result ? { version, payload, result } : null)
}
function remember(payload: string, result: Generated) {
  library.delete(payload)
  if (library.size >= 6) library.delete(library.keys().next().value!)
  library.set(payload, result)
  return result
}
async function build(
  d: Design,
  preview: (slots: Generated['preview']) => Promise<void>,
  signal?: AbortSignal,
  localId?: string
): Promise<Generated> {
  const payload = recipe(d)
  const cached = library.get(payload)
  if (cached) return remember(payload, cached)
  if (localId) {
    const saved = (await checkedCache(localId).catch(() => null)) as {
      version: string
      payload: string
      result: Generated
    } | null
    signal?.throwIfAborted()
    if (
      saved?.version === version &&
      saved.payload === payload &&
      saved.result?.checks?.L &&
      saved.result.checks.R
    )
      return remember(payload, saved.result)
  }
  const liveRequest = new AbortController()
  const response = await fetch('/live/armor', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: payload,
    signal: signal ? AbortSignal.any([signal, liveRequest.signal]) : liveRequest.signal,
  })
  // Both responses must pass the same complete-mesh validation. Only the
  // winning response can update the library or become exportable.
  const live = () => readGeometry(d, payload, response, preview)
  try {
    const result =
      response.headers.get('X-Geometry-Cache') === 'miss'
        ? await withCheckedReplay(payload, signal, live, (res) => readGeometry(d, payload, res))
        : await live()
    signal?.throwIfAborted()
    return remember(payload, result)
  } finally {
    liveRequest.abort()
  }
}
async function readGeometry(
  d: Design,
  payload: string,
  response: Response,
  preview?: (slots: Generated['preview']) => Promise<void>
): Promise<Generated> {
  if (response.status === 429) throw Error('Geometry engine busy. Retry this revision in a moment.')
  if (!response.ok || !response.body || !response.headers.get('content-type')?.includes('ndjson'))
    throw Error('Geometry service unavailable (' + response.status + '). Start the CAD worker and retry.')
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  // Keep accepted custom parts in place while the next batch streams in.
  const views: Generated['preview'] = {}
  const previousViews: Generated['preview'] = {}
  const last = Array.from(library).at(-1)
  if (last) {
    const previous = JSON.parse(last[0])
    const current = JSON.parse(payload)
    for (const k of slots) {
      if (last[1].preview[k] && JSON.stringify(previous[k]) === JSON.stringify(current[k]))
        previousViews[k] = last[1].preview[k]
    }
  }
  let pending = ''
  try {
    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      pending += value
      let split
      while ((split = pending.indexOf('\n')) >= 0) {
        const row = JSON.parse(pending.slice(0, split))
        pending = pending.slice(split + 1)
        if (row.error) throw Error(row.error)
        if (row.preview) {
          views[row.preview] = row.pieces
          const visible = { ...previousViews, ...views }
          // Avoid replacing the dragged surface with the base kit while
          // waiting for the corresponding CAD part to arrive.
          if (slots.every((k) => visible[k] || (!d.slots[k].shape && !d.slots[k].tool) || covered(d, k)))
            await preview?.(visible)
        } else if (row.prints && row.checks) {
          for (const k of slots.filter((k) => !covered(d, k) && (d.slots[k].shape || d.slots[k].tool))) {
            if (!views[k]?.length || views[k].length !== row.prints[k]?.length)
              throw Error('Missing checked print for ' + k)
          }
          return { preview: views, prints: row.prints, checks: row.checks }
        }
      }
    }
    throw Error('Geometry connection closed before checks completed')
  } finally {
    void reader.cancel().catch(() => {})
  }
}
function prepare(d: Design, catalog: Catalog) {
  // A published outline can use its static proof only while every geometric
  // parameter matches. Painting leaves the proof valid. Edits go through CAD.
  const base = catalog.robots.find((r) => r.id === d.base)
  const baked = (base?.slots || base?.defaults) && recipe(fresh(base)) === recipe(d) ? base : undefined
  const custom = slots.some((k) => d.slots[k].shape || d.slots[k].tool)
  return { baked, custom, ready: stockParts(d, baked) }
}
async function stockParts(d: Design, baked?: Robot) {
  const rows = await Promise.all(
    slots.map(async (slot) => {
      const part = d.slots[slot]
      if (slot.startsWith('hand')) {
        if (part.wrist === 'wrench') {
          const key = slot === 'handL' ? 'cap_wrench_left' : 'cap_wrench_right'
          return [
            {
              slot,
              key,
              color: paint(d, slot),
              file: 'wrench.part',
              mesh: await load<MeshData>('wrench.bin'),
            },
          ]
        }
        const key = slot === 'handL' ? 'fist_left' : 'fist_right'
        const { fist } = await load<Record<string, MeshData>>('frame.bin')
        return [{ slot, key, color: paint(d, slot), file: key + '.part', mesh: fist }]
      }
      const model = await load<Record<string, Worn[]>>(part.kit + '/model.bin')
      const pieces = model[slot]
      return pieces.map((p) => ({
        slot,
        key: p.key,
        file: part.kit + '/' + p.key + '.part',
        color: paint(d, slot, p.trim),
        mesh: p.mesh,
      }))
    })
  )
  const compose = (view: Generated['preview'], prints?: Generated['prints']): Piece[] =>
    slots.flatMap((slot, i) => {
      const tool = d.slots[slot].tool
      if (covered(d, slot)) return []
      if (!view[slot]) return rows[i]
      const keys = tool ? toolKeys(tool, slot) : rows[i].map((r) => r.key)
      if (view[slot].length !== keys.length) throw Error('Missing pieces for ' + slot)
      return view[slot].map((p, j) => {
        if (keys[j] !== p.key) throw Error('Geometry mismatch for ' + slot)
        return {
          slot,
          key: p.key,
          color: tool
            ? p.key.startsWith('bell_plug_')
              ? (tool.plugColor ?? d.colors[2])
              : p.key.startsWith('cap_')
                ? (tool.color ?? d.colors[1])
                : (tool.rings[j].color ?? paint(d, slot))
            : paint(d, slot, p.trim),
          mesh: p.mesh,
          jetMoves: p.jetMoves,
          file: baked ? baked.id + '/' + p.key + '.part' : '',
          print: prints?.[slot]?.[j],
        }
      })
    })
  return { rows, compose }
}

// The server-side social renderer never exports, saves or caches a print.
// Only its isolated browser has a route to the preview-only CAD endpoint.
export async function cardPieces(d: Design, catalog: Catalog) {
  const { ready, baked, custom } = prepare(d, catalog)
  const { rows, compose } = await ready
  if (!custom) return rows.flat()
  if (baked)
    return compose(await load<Generated['preview']>(baked.id + (baked.slots ? '/model.bin' : '/tools.bin')))
  const response = await fetch('/visual', { method: 'POST', body: recipe(d) })
  if (!response.ok) throw Error('Card geometry unavailable')
  const view: Generated['preview'] = {}
  for (const line of (await response.text()).trim().split('\n')) {
    const row = JSON.parse(line)
    if (row.error || !row.preview) throw Error('No card geometry')
    view[row.preview] = row.pieces
  }
  for (const k of slots)
    if (!covered(d, k) && (d.slots[k].shape || d.slots[k].tool) && !view[k])
      throw Error('Incomplete card geometry')
  return compose(view)
}

export async function inventory(
  d: Design,
  catalog: Catalog,
  onPreview?: (parts: Piece[]) => void,
  signal?: AbortSignal,
  localId?: string,
  onStock?: (parts: Piece[]) => void
) {
  const { ready, baked, custom } = prepare(d, catalog)
  if (custom) {
    // Fetch the stock meshes and start CAD together. A shared link may show
    // the known parts early, but never substitute a stock part for a custom one.
    const stock = ready.then((kit) => {
      if (!baked && onStock && !signal?.aborted)
        onStock(
          kit.rows.flat().filter(({ slot }) => {
            const part = d.slots[slot]
            return !part.shape && !part.tool && !covered(d, slot)
          })
        )
      return kit
    })
    const generated = baked
      ? load<Generated['preview']>(baked.id + (baked.slots ? '/model.bin' : '/tools.bin')).then(
          (preview) => ({
            preview,
            prints: {},
            checks: { L: baked.checks.left, R: baked.checks.right },
          })
        )
      : build(d, async (view) => onPreview?.((await stock).compose(view)), signal, localId)
    const [{ compose }, output] = await Promise.all([stock, generated])
    const list = compose(output.preview, output.prints)
    const expected = slots.reduce((n, k) => {
      const tool = d.slots[k].tool
      return tool ? n + toolKeys(tool, k).length - 2 : n
    }, 22)
    if (list.length !== expected) throw Error('Incomplete armor')
    return Object.assign(list, { checks: output.checks as Proof | undefined })
  }
  return Object.assign((await ready).rows.flat() as Piece[], { checks: undefined as Proof | undefined })
}
export function frameParts(catalog: Catalog, d: Design) {
  return catalog.frame
    .filter((k) => !k.startsWith('fist_'))
    .map((key) => ({ key, file: key + '.part', color: d.colors[1], slot: 'frame' }))
}
