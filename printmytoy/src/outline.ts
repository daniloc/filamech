import { liveSlider } from './slider'
import type { Site } from './design'
import { bounds, lenses, surfaces, type Shape } from './shapes'
import { dimension, limits, setLens } from './limits'
const title = (s: string) =>
  s.replace(/[A-Z]/g, (c) => ' ' + c.toLowerCase()).replace(/^./, (c) => c.toUpperCase())

function node<K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', text = '') {
  const el = document.createElement(tag)
  el.className = cls
  el.textContent = text
  return el
}
export function outlineForm(
  host: HTMLElement,
  site: Site,
  initial: Shape | undefined,
  apply: (s: Shape) => void,
  select: () => void,
  preview: (s: Shape) => void
) {
  const config = bounds[site]
  const shape: Shape = structuredClone(initial ?? { dimensions: {} })
  const dims = (shape.dimensions ??= {})
  const fields = Object.keys(config.fields)
  const sections = [...(config.sections ?? [])]
  if (site === 'head') sections.push('Visor')
  if (host.dataset.site !== site) {
    host.dataset.site = site
    host.dataset.section = '0'
    host.dataset.panel = 'front'
  }
  host.replaceChildren()
  const save = () => apply(structuredClone(shape))
  function choose(
    parent: HTMLElement,
    name: string,
    opts: readonly string[],
    value: string,
    change: (value: string) => void
  ) {
    const label = node('label', 'setting', name)
    const select = node('select')
    for (const opt of opts) select.add(new Option(opt[0].toUpperCase() + opt.slice(1), opt))
    select.value = value
    select.onchange = () => {
      change(select.value)
      save()
    }
    label.append(select)
    parent.append(label)
  }
  function segment(name: string, opts: string[], index: number, change: (i: number) => void) {
    const bar = node('div', 'segment')
    bar.setAttribute('role', 'group')
    bar.setAttribute('aria-label', name)
    opts.forEach((text, i) => {
      const b = node('button', '', text)
      b.setAttribute('aria-pressed', String(i === index))
      b.onclick = () => {
        for (const item of bar.children) item.setAttribute('aria-pressed', String(b === item))
        change(i)
      }
      bar.append(b)
    })
    host.append(bar)
  }
  const body = node('div', 'measures')
  const appearance = node('div', 'measures')
  const refreshers: (() => void)[] = []
  function slider(parent: HTMLElement, key: string, labelText: string, back = false) {
    const row = node('div', 'measure')
    const head = node('div', 'measure-head')
    const label = node('label', '', labelText)
    const value = node('output')
    const reset = node('button', back ? 'measure-reset link' : 'measure-reset', back ? 'Match front' : '↺')
    const track = node('div', 'measure-track')
    const min = node('span'),
      max = node('span'),
      input = node('input')
    input.type = 'range'
    input.id = 'measure-' + (back ? 'rear-' : '') + key
    label.htmlFor = input.id
    value.htmlFor.add(input.id)
    const name = (back ? 'Rear ' : '') + title(key)
    input.setAttribute('aria-label', name)
    const percent = key === 'bulk' || key === 'roundness'
    input.step = percent ? '1' : '0.1'
    const unit = percent ? '%' : ' mm'
    const set = (n: number) => {
      if (key === 'roundness') shape.roundness = n
      else if (back) (shape.calf ??= {})[key] = n
      else dims[key] = n
    }
    const refresh = () => {
      const [lo, hi] = limits(site, shape, key, back)
      const n = dimension(site, shape, key, back)
      input.min = String(lo)
      input.max = String(hi)
      input.value = String(n)
      input.disabled = lo === hi
      min.textContent = String(lo)
      max.textContent = String(hi)
      value.textContent = n.toFixed(percent ? 0 : 1) + unit
      input.setAttribute('aria-valuetext', value.textContent)
      const pos = (v: number) => (hi === lo ? 0 : (100 * (v - lo)) / (hi - lo)) + '%'
      input.style.setProperty('--fill', pos(n))
      const original = back ? dimension(site, shape, key) : key === 'roundness' ? 75 : config.fields[key][0]
      const canReset = original >= lo && original <= hi
      reset.disabled = !canReset || (back ? shape.calf?.[key] === undefined : n === original)
      reset.title = canReset
        ? (back ? 'Match front' : 'Reset ' + name.toLowerCase()) + ' · ' + original + unit
        : 'Adjust the neighboring dimensions first'
      reset.setAttribute('aria-label', (back ? 'Match front ' : 'Reset ') + name.toLowerCase())
      if (back) reset.textContent = shape.calf?.[key] === undefined ? 'Linked' : 'Match front'
    }
    liveSlider(
      input,
      () => {
        set(input.valueAsNumber)
        refreshers.forEach((fn) => fn())
        preview(shape)
      },
      save
    )
    reset.onclick = () => {
      if (back) delete shape.calf![key]
      else if (key === 'roundness') delete shape.roundness
      else delete dims[key]
      refreshers.forEach((fn) => fn())
      save()
    }
    refreshers.push(refresh)
    refresh()
    head.append(label, value, reset)
    track.append(min, input, max)
    row.append(head, track)
    parent.append(row)
  }
  if (site !== 'hand')
    choose(
      host,
      'Surface',
      surfaces,
      shape.surface ?? 'smooth',
      (v) => (shape.surface = v as Shape['surface'])
    )
  if (config.sections) slider(appearance, 'roundness', 'Roundness')
  host.append(appearance)
  if (site === 'forearm') {
    const note = node('p', 'fine')
    const refresh = () => {
      note.hidden = limits(site, shape, 'roundness')[1] === 100
      note.textContent = 'Widen the narrowest section for more roundness around the bone.'
    }
    refresh()
    refreshers.push(refresh)
    appearance.append(note)
  }
  const persistent = refreshers.length
  function draw() {
    body.replaceChildren()
    refreshers.length = persistent
    const index = Number(host.dataset.section)
    const section = sections[index]
    const back = host.dataset.panel === 'back'
    if (section === 'Visor') {
      choose(body, 'Visor shape', lenses, shape.visor ?? 'Capsule', (v) => {
        setLens(shape, v as NonNullable<Shape['visor']>)
        draw()
        body.querySelector('select')?.focus({ preventScroll: true })
      })
    }
    const group = section ? fields.slice(3 * index, section === 'Visor' ? undefined : 3 * index + 3) : fields
    for (const key of group) {
      if (key === 'visorStroke' && (shape.visor ?? 'Capsule') === 'Capsule') continue
      const label = section ? key.match(/[A-Z][a-z]+$/)![0] : title(key)
      slider(body, key, label, back)
    }
    if (section === 'Visor' && shape.visor !== 'Capsule' && shape.visor)
      body.append(node('p', 'fine', 'Symbols fit within 16 mm and need at least 4.6 mm of height.'))
    if (section && section !== 'Visor') {
      const label = node('label', 'crease')
      const crease = node('input')
      crease.type = 'checkbox'
      crease.checked = !!shape.creases?.includes(section)
      crease.onchange = () => {
        shape.creases = (shape.creases ?? []).filter((k) => k !== section)
        if (crease.checked) shape.creases.push(section)
        save()
      }
      label.append(crease, 'Crease at ' + section.toLowerCase() + (site === 'shin' ? ' on both panels' : ''))
      body.append(label)
    }
  }
  if (site === 'shin')
    segment('Shin panel', ['Front', 'Rear'], host.dataset.panel === 'back' ? 1 : 0, (i) => {
      host.dataset.panel = i ? 'back' : 'front'
      draw()
      select()
    })
  if (sections.length)
    segment('Outline section', sections, Number(host.dataset.section), (i) => {
      host.dataset.section = String(i)
      draw()
      select()
    })
  host.append(body)
  draw()
}
