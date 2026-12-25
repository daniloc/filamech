import { validate, type Design, type Catalog } from './design.ts'
export { modelCode, modelLink, sharedCode, fromCode } from './links.ts'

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
