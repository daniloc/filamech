import {
  type Design,
  type Edit,
  type Side,
  slotNames,
  examples,
  defaultJet,
  jetIndex,
  profiles,
  type Tool,
} from './design.ts'
import { insert, remove } from './stack.ts'

// Recover each arm independently. A kit or shared link can start with tools
// already fitted, in which case its underlying kit supplies the sleeve.
export function sleeveEdits(model: Design, side: Side, history: Design[]) {
  const edits: Edit[] = []
  for (const key of slotNames('forearm', side)) {
    const part = model.slots[key]
    if (!part.tool) continue
    const previous = history.findLast((d) => !d.slots[key].tool)?.slots[key]
    const arm = { part: 'forearm', side: key === 'forearmL' ? 'Left' : 'Right' } as const
    edits.push({
      ...arm,
      kit: previous?.kit ?? part.kit,
      color: previous ? (previous.color ?? null) : part.color,
    })
    if (previous?.shape) edits.push({ ...arm, shape: previous.shape })
  }
  return edits
}

export function toolEditor(
  root: HTMLElement,
  update: (tool: Tool, index?: number) => void,
  select: (index: number) => void
) {
  const get = (id: string) => root.querySelector<HTMLInputElement>('#' + id)!
  const picker = root.querySelector<HTMLSelectElement>('#band-profile')!
  const cap = root.querySelector<HTMLSelectElement>('#cap')!
  for (const p of profiles) picker.add(new Option(p[0].toUpperCase() + p.slice(1), p))
  return function render(selected: Tool, base: string, metal: string, visor: string, index: number) {
    const tool = structuredClone(selected)
    const { rings } = tool,
      editingCap = index === jetIndex,
      accelerator = tool.cap === 'accelerator',
      editingJet = editingCap && tool.cap !== 'wrench',
      jet = tool.jet ?? defaultJet,
      ring = rings[editingCap ? 0 : index]
    const buttons = get('bands')
    buttons.replaceChildren()
    for (const [i, row] of rings.entries()) {
      const b = document.createElement('button')
      const swatch = document.createElement('span')
      swatch.className = 'ring-swatch ' + row.profile
      swatch.style.backgroundColor = row.color ?? base
      b.append(swatch)
      b.title = (i ? 'Ring ' + (i + 1) : 'Elbow collar') + ' · ' + row.profile + ' · ' + row.height + ' mm'
      b.setAttribute('aria-label', b.title)
      b.setAttribute('aria-pressed', String(index === i))
      b.onclick = () => {
        select(i)
      }
      buttons.append(b)
    }
    {
      const b = document.createElement('button')
      const swatch = document.createElement('span')
      swatch.className = accelerator
        ? 'ring-swatch accelerator'
        : tool.cap === 'cannon'
          ? 'ring-swatch jet ' + jet.profile
          : 'ring-swatch wrench'
      swatch.style.backgroundColor = tool.color ?? metal
      b.append(swatch)
      b.title = accelerator ? 'Shape accelerator' : tool.cap === 'cannon' ? 'Shape cannon' : 'Wrench cap'
      b.setAttribute('aria-label', b.title)
      b.setAttribute('aria-pressed', String(editingCap))
      b.onclick = () => select(jetIndex)
      buttons.append(b)
    }
    const wrench = editingCap && !editingJet
    picker.parentElement!.hidden = get('band-size').hidden = wrench
    get('band-name').textContent = wrench
      ? 'Wrench'
      : editingJet
        ? accelerator
          ? 'Accelerator'
          : 'Jet cannon'
        : index
          ? ring.profile[0].toUpperCase() + ring.profile.slice(1) + ' ring'
          : 'Elbow collar'
    get('add-band').disabled = rings.length >= 5
    get('remove-band').hidden = editingCap
    get('ring-help').hidden = editingCap
    get('jet-help').hidden = !editingJet
    if (editingJet)
      get('jet-help').textContent = accelerator
        ? 'Drag the side grip to widen the coils, the end grip to space them out and the orange grip to resize the core. Print the flat face down.'
        : 'Pull the side grip to widen the cowl and the end grip to lengthen it. The orange grip adjusts the center bell. Both rims print face down.'
    get('band-color').hidden = get('band-reset').hidden = editingJet
    get('remove-band').disabled = !index || rings.length <= 2
    get('add-band').onclick = () => {
      update({ ...tool, rings: insert(tool) }, rings.length)
    }
    get('remove-band').onclick = () => update({ ...tool, rings: remove(tool, index) })
    picker.value = editingJet ? jet.profile : ring.profile
    picker.setAttribute(
      'aria-label',
      editingJet ? (accelerator ? 'Accelerator profile' : 'Cannon profile') : 'Ring profile'
    )
    picker.onchange = () => {
      const profile = picker.value as typeof ring.profile
      if (editingJet) tool.jet = { ...jet, profile }
      else ring.profile = profile
      update(tool)
    }
    cap.value = tool.cap
    cap.onchange = () => {
      tool.cap = cap.value as Tool['cap']
      if (tool.cap === 'wrench') {
        delete tool.jet
        delete tool.plugColor
      } else tool.jet = { ...examples[tool.cap].jet! }
      update(tool, jetIndex)
    }
    get('bell-plug').hidden = tool.cap === 'wrench'
    const plugLabel = accelerator ? 'Core plug' : 'Bell plug'
    root.querySelector('label[for="plug-color"]')!.textContent = plugLabel
    get('plug-color').setAttribute('aria-label', plugLabel + ' color')
    const plug = get('plug-color')
    plug.value = tool.plugColor ?? visor
    plug.onchange = () => {
      tool.plugColor = plug.value
      update(tool, jetIndex)
    }
    get('plug-reset').disabled = tool.plugColor === undefined
    get('plug-reset').onclick = () => {
      delete tool.plugColor
      update(tool, jetIndex)
    }
    get('band-size').textContent = editingJet
      ? (accelerator ? 'Coils ' : 'Cowl ') +
        jet.width +
        (accelerator ? ' · Core ' : ' · Bell ') +
        jet.bell +
        ' · Length ' +
        jet.length +
        ' mm'
      : ring.height.toFixed(1) +
        ' mm tall · ' +
        ring.thickness.toFixed(1) +
        ' mm thick' +
        (ring.flare ? ' · ' + ring.flare.toFixed(1) + ' mm rim' : '')
    for (const [id, part, fallback] of [
      ['band', ring, base],
      ['cap', tool, metal],
    ] as const) {
      const color = get(id + '-color')
      color.value = part.color ?? fallback
      color.onchange = () => {
        part.color = color.value
        update(tool)
      }
      get(id + '-reset').disabled = !part.color
      get(id + '-reset').onclick = () => {
        delete part.color
        update(tool)
      }
    }
  }
}
