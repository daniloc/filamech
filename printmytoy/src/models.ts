import { gzipSync, gunzipSync, strFromU8, strToU8 } from 'fflate'
import { validate, type Design, type Catalog } from './design.ts'

const prefix = 'PMT1.'
const maxBytes = 32000
const encode = (data: Uint8Array) =>
  btoa(String.fromCharCode(...data))
    .replaceAll('+', '-')
    .replaceAll('/', '_')
    .replace(/=+$/, '')
export function modelCode(design: Design) {
  const bytes = strToU8(JSON.stringify(design))
  if (bytes.length > maxBytes) throw Error('Design too large')
  return prefix + encode(gzipSync(bytes, { level: 9, mtime: 0 }))
}
// Share only the portable recipe. Never inherit an example, session or
// unrelated query parameters from the sender's current location.
export function modelLink(design: Design, origin: string) {
  const url = new URL('/customize', origin)
  url.searchParams.set('robot', design.base)
  url.hash = 'design=' + modelCode(design)
  return url.href
}
export function sharedCode(url: URL) {
  if (url.pathname !== '/customize') return null
  return new URLSearchParams(url.hash.slice(1)).get('design')
}
export function fromCode(input: string, catalog: Catalog) {
  let code = input.replace(/\s/g, '')
  if (/^https?:\/\//i.test(code)) {
    try {
      code = sharedCode(new URL(code)) ?? ''
    } catch {
      code = ''
    }
    if (!code) throw Error('Paste the complete robot link, including #design= and the code.')
  }
  if (!code.startsWith(prefix)) throw Error('Paste a robot link or a code beginning with PMT1.')
  let result: Design
  try {
    const payload = code.slice(prefix.length)
    if (payload.length > 44000 || !/^[a-zA-Z0-9_-]+$/.test(payload)) throw Error()
    const bytes = Uint8Array.from(atob(payload.replaceAll('-', '+').replaceAll('_', '/')), (c) =>
      c.charCodeAt(0)
    )
    if (bytes.length < 18 || encode(bytes) !== payload) throw Error()
    const footer = new DataView(bytes.buffer, bytes.length - 8)
    const size = footer.getUint32(4, true)
    if (!size || size > maxBytes) throw Error()
    const json = gunzipSync(bytes, { out: new Uint8Array(maxBytes + 1) })
    // fflate's synchronous decoder does not validate the gzip CRC.
    const checksum = gzipSync(json, { level: 0, mtime: 0 }).slice(-8, -4)
    if (json.length !== size || checksum.some((c, i) => c !== footer.getUint8(i))) throw Error()
    result = JSON.parse(strFromU8(json))
  } catch {
    throw Error('This robot code is incomplete or damaged. Copy the entire code and try again.')
  }
  return validate(result, catalog)
}

export type SavedModel = { id: string; name: string; updated: number; design: Design }
const key = 'printmytoy-model-1:'
export const draftKey = 'printmytoy-draft-1'
export function models(store: Storage, catalog: Catalog) {
  function read(id: string) {
    const raw = store.getItem(key + id)
    if (!raw) return
    const item: SavedModel = JSON.parse(raw)
    if (item.id !== id || typeof item.name !== 'string' || !Number.isFinite(item.updated))
      throw Error('Invalid saved robot')
    validate(item.design, catalog)
    return item
  }
  function list() {
    const items: SavedModel[] = []
    for (let i = 0; i < store.length; i++) {
      const id = store.key(i)
      if (!id?.startsWith(key)) continue
      try {
        const model = read(id.slice(key.length))
        if (model) items.push(model)
      } catch {
        /* A damaged entry must not hide other robots. */
      }
    }
    return items.sort((a, b) => b.updated - a.updated)
  }
  function save(design: Design, name: string, current?: SavedModel) {
    const previous = current && read(current.id)
    // Two tabs may have opened the same robot. Preserve both branches on conflict.
    const same = previous && current && previous.updated === current.updated
    const id = same ? previous.id : crypto.randomUUID()
    const updated = Math.max(Date.now(), (previous?.updated ?? 0) + 1)
    const title = name.trim().slice(0, 60) || 'Untitled robot'
    let label = title
    if (!same) {
      const taken = new Set(list().map((item) => item.name))
      for (let i = 2; taken.has(label); i++) {
        const suffix = ' ' + i
        label = title.slice(0, 60 - suffix.length) + suffix
      }
    }
    const item = { id, updated, design, name: label }
    store.setItem(key + id, JSON.stringify(item))
    store.setItem(draftKey, JSON.stringify(design))
    store.setItem(draftKey + '-id', id)
    return item
  }
  function last() {
    const draft = store.getItem(draftKey)
    if (!draft) return
    const model = read(store.getItem(draftKey + '-id') ?? '')
    if (model && JSON.stringify(model.design) === draft) return model
    const design = validate(JSON.parse(draft), catalog)
    return save(design, 'Recovered draft')
  }
  function remove(id: string) {
    if (store.getItem(draftKey + '-id') === id) {
      store.removeItem(draftKey)
      store.removeItem(draftKey + '-id')
    }
    store.removeItem(key + id)
  }
  return { save, list, last, remove }
}
