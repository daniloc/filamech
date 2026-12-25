import { publicLink } from './links'
import { fromCode, modelCode, type models, type SavedModel } from './models'
import type { Catalog, Design } from './design'
import { checkedCache } from './checked'

const get = (id: string) => document.getElementById(id)!
const button = (id: string) => get(id) as HTMLButtonElement

export function modelDialog(
  catalog: Catalog,
  shelf: ReturnType<typeof models> | undefined,
  design: Design,
  base: string,
  current: SavedModel | undefined,
  save: (name: string, copy: boolean) => SavedModel,
  open: (d: Design, item?: SavedModel) => Promise<void>,
  removed: () => void
) {
  const dialog = get('models') as HTMLDialogElement
  const name = get('model-name') as HTMLInputElement
  const code = get('robot-code') as HTMLTextAreaElement
  const status = get('model-status')
  const list = get('model-list')
  const error = (e: unknown) => {
    status.textContent = e instanceof Error ? e.message : String(e)
  }
  const paste = (visible: boolean) => {
    get('import-code').hidden = !visible
    button('paste-code').setAttribute('aria-expanded', String(visible))
    code.value = ''
    status.textContent = ''
    if (visible) code.focus()
  }
  async function load(d: Design, item?: SavedModel) {
    dialog.close()
    // The editor keeps the previous robot until the new fit succeeds.
    try {
      await open(d, item)
    } catch (e) {
      if (document.body.dataset.page === 'edit') {
        error(e)
        dialog.showModal()
      }
    }
  }
  function render() {
    name.value = current?.name ?? base
    button('rename').hidden = !current
    button('save-copy').textContent = current ? 'Save a copy' : 'Save robot'
    button('save-copy').disabled = !shelf
    list.replaceChildren()
    const items = shelf?.list()
    if (!items?.length)
      list.textContent = shelf
        ? 'Your first saved robot will appear here.'
        : 'Local storage unavailable. Copy a code to keep this design.'
    for (const item of items ?? []) {
      const row = document.createElement('div'),
        select = document.createElement('button')
      row.className = 'row'
      const selected = item.id === current?.id && item.updated === current.updated
      const palette = document.createElement('span')
      palette.className = 'model-colors'
      for (const color of item.design.colors) {
        const swatch = document.createElement('span')
        swatch.style.backgroundColor = color
        palette.append(swatch)
      }
      const label = document.createElement('span'),
        date = document.createElement('small')
      label.textContent = item.name
      date.textContent =
        (selected ? 'Editing · ' : '') +
        new Date(item.updated).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
      label.append(date)
      select.append(palette, label)
      if (selected) select.setAttribute('aria-current', 'true')
      select.onclick = () => (selected ? dialog.close() : void load(item.design, item))
      row.append(select)
      if (!selected) {
        const remove = document.createElement('button')
        remove.textContent = 'Delete'
        remove.setAttribute('aria-label', 'Delete ' + item.name)
        remove.onclick = () => {
          if (!confirm('Delete “' + item.name + '” from this browser?')) return
          shelf!.remove(item.id)
          void checkedCache(item.id, null).catch(() => {})
          removed()
          render()
        }
        row.append(remove)
      }
      list.append(row)
    }
  }
  function store(copy: boolean) {
    try {
      const next = name.value.trim() || base
      current = save(copy && current?.name === next ? next + ' copy' : next, copy)
      render()
      status.textContent = 'Saved in this browser.'
    } catch (e) {
      error(e)
    }
  }
  button('close-models').onclick = () => dialog.close()
  button('save-copy').onclick = () => store(true)
  button('rename').onclick = () => store(false)
  button('paste-code').onclick = () => paste(get('import-code').hidden)
  button('load-code').onclick = () => {
    try {
      void load(fromCode(code.value, catalog))
    } catch (e) {
      error(e)
      code.focus()
    }
  }
  async function copy(link: boolean) {
    paste(false)
    try {
      const text = link ? publicLink(design, location.origin) : modelCode(design)
      try {
        await navigator.clipboard.writeText(text)
        status.textContent = link ? 'Robot link copied.' : 'Robot code copied.'
      } catch {
        paste(true)
        code.value = text
        code.select()
        status.textContent = link ? 'Copy the selected robot link.' : 'Copy the selected robot code.'
      }
    } catch (e) {
      error(e)
    }
  }
  button('copy-link').onclick = () => copy(true)
  button('copy-code').onclick = () => copy(false)
  paste(false)
  render()
  dialog.showModal()
}
