import { showUsage } from './usage'
import { zipName, armGuide, filamentTip, frameMaterials } from './assembly'
import { models, modelLink, sharedCode, fromCode, type SavedModel } from './models'
import { shareRobot } from './share'
import { modelDialog } from './library'
import type { Shape } from './shapes'
import './style.css'
import './cover.css'
import './icons'
import type { studio } from './studio'
import { poses, type PoseName } from './poses'
import { keepGeometry, inventory, frameParts, type Piece } from './assets'
import {
  labels,
  examples,
  caps,
  jetIndex,
  covered,
  sites,
  colors,
  pairs,
  sides,
  slotNames,
  fresh,
  change,
  paint,
  confirmed,
  validate,
  assertRevision,
  type Design,
  type Catalog,
  type Side,
  type Site,
  type Edit,
} from './design'
import { sleeveEdits, toolEditor } from './tools'
import { outlineForm } from './outline'
import type { Proof } from './assets'
import { connect } from './live'
import { manual } from './manual'
import { analytics } from './analytics'

const el = (id: string) => document.getElementById(id)!
const input = (id: string) => el(id) as HTMLInputElement
const select = (id: string) => el(id) as HTMLSelectElement
const btn = (id: string) => el(id) as HTMLButtonElement
const link = (id: string) => el(id) as HTMLAnchorElement
const pressed = (b: HTMLElement, v: boolean) => b.setAttribute('aria-pressed', String(v))
const on = (id: string, fn: () => unknown) =>
  (el(id).onclick = () => void Promise.resolve().then(fn).catch(report))
let toastTimer: number
function report(error: unknown) {
  el('toast').textContent = String(error).replace(/^Error: /, '')
  el('toast').hidden = false
  clearTimeout(toastTimer)
  toastTimer = window.setTimeout(() => (el('toast').hidden = true), 3900)
}
function download(blob: Blob, name: string) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  document.body.append(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(a.href), 60000)
}
function controls(id: string, choices: string[], choose: (s: string) => void) {
  for (const name of choices) {
    const b = document.createElement('button')
    b.textContent = name
    b.onclick = () => choose(name)
    el(id).append(b)
  }
}
function setChoice(id: string, chosen: string) {
  for (const b of el(id).querySelectorAll('button')) pressed(b, b.textContent === chosen)
}
async function start() {
  const track = analytics(import.meta.env.PROD, import.meta.env.VITE_ANALYTICS_HOST)
  const catalog: Catalog = await fetch('/kits/catalog.json').then((r) => r.json())
  const robots = catalog.robots
  const preset = select('pose-preset')
  const animate = btn('animate')
  for (const [name, pose] of Object.entries(poses)) preset.add(new Option(pose.label, name))
  preset.value = 'stand'
  let robot = robots.find((r) => r.id === new URLSearchParams(location.search).get('robot')) ?? robots[0]
  let design = fresh(robot),
    revision = 0,
    site: Site = 'head',
    side: Side = 'Both',
    page = 'home',
    tab = 'design'
  let viewer: Awaited<ReturnType<typeof studio>> | undefined,
    pieces: Piece[] = [],
    socket: WebSocket | undefined
  let exploded = false,
    bare = false,
    focus = false,
    posing = false,
    animating = false
  let last: Design | undefined
  const undo: Design[] = [],
    redo: Design[] = []
  let proof: Proof | undefined,
    checking: AbortController | undefined,
    remoteCheck: AbortController | undefined
  let packing = false
  const first = () => slotNames(site, side)[0]
  let shelf: ReturnType<typeof models> | undefined, active: SavedModel | undefined
  function backup() {
    try {
      shelf ??= models(localStorage, catalog)
      return shelf.last()
    } catch {
      return undefined
    }
  }
  let previousDraft = backup()
  function save(name = active?.name ?? robot.name, copy = false) {
    if (!shelf) throw Error('Local saving unavailable. Download a design file instead.')
    active = shelf.save(design, name, copy ? undefined : active)
    previousDraft = active
    last = design
    keepGeometry(design, active.id).catch(() =>
      report('Design saved. Mesh storage unavailable, so reopening may require a fit check.')
    )
    return active
  }
  const format = () => select('format').value
  function syncLink() {
    // The history entry may reconnect a reload to its local copy. The
    // shareable URL carries no storage ID or other browser-specific state.
    try {
      const url = new URL(modelLink(design, location.origin))
      if (format() === 'stl') url.searchParams.set('format', 'stl')
      history.replaceState({ modelId: active?.id }, '', url)
    } catch {
      report('Could not update the robot link. Download JSON to keep a copy.')
    }
  }
  let ring = 0
  // The inspector can get ahead of the single CAD worker. Coalesce subsequent
  // changes against the latest local draft, never against a stale proof.
  let editing: Design | undefined, queued: Design | undefined
  let outlineKey = ''
  function showSelection(model = editing ?? design) {
    const active = page === 'edit' && tab === 'design'
    const slots = active ? slotNames(site, side) : []
    const tool = model.slots[first()].tool
    const outline = el('outline')
    const detail = outline.hidden
      ? ''
      : site === 'head' && outline.dataset.section === '3'
        ? 'visor'
        : site === 'shin'
          ? 'shin_' + outline.dataset.panel
          : ''
    viewer?.selection(slots, tool && !el('stack').hidden ? ring : undefined, detail)
    showModeNote()
  }
  function showModeNote() {
    const note = el('mode-note')
    const poseNote = !preset.value
      ? 'Choose a preset to animate. Use Select part to edit armor.'
      : animating
        ? 'Drag a limb to stop the animation and adjust the pose.'
        : 'Choose a pose or drag a limb. Use Select part to edit armor.'
    note.textContent = bare
      ? 'Armor is hidden. Turn off Skeleton to see your edits.'
      : posing
        ? poseNote
        : exploded && !el('stack').hidden
          ? 'Turn off exploded view to use the gauntlet handles.'
          : ''
    note.hidden = !note.textContent
  }
  let live: Shape | undefined
  let frame = 0
  function drawPreview() {
    frame = 0
    if (live) viewer?.previewOutline(site, slotNames(site, side), live)
  }
  function lockFiles(busy: boolean) {
    btn('share').disabled = page === 'edit' && busy
    for (const id of ['library', 'open', 'resume', 'save']) btn(id).disabled = busy
    if (busy) for (const id of ['export', 'plug-export', 'undo', 'redo']) btn(id).disabled = true
  }
  function preview(shape: Shape) {
    if (!live) {
      el('proof').hidden = true
      el('checking').hidden = false
      el('checking').textContent = 'Preview · Release to check fit'
      lockFiles(true)
    }
    live = shape
    if (!frame) frame = requestAnimationFrame(drawPreview)
  }
  function endPreview() {
    if (!live) return
    if (frame) {
      cancelAnimationFrame(frame)
      drawPreview()
    }
    live = undefined
    el('checking').hidden = !checking
  }
  function syncOutline(shape: Shape) {
    const key = (value: typeof shape) => JSON.stringify([site, side, value])
    if (outlineKey === key(shape)) return
    outlineKey = key(shape)
    outlineForm(
      el('outline'),
      site,
      shape,
      (shape) => {
        outlineKey = key(shape)
        patch({ shape })
      },
      () => showSelection(),
      preview
    )
  }
  const renderTool = toolEditor(
    el('stack'),
    (tool, index) => {
      if (index !== undefined) ring = index
      patch({ tool })
    },
    (index) => {
      ring = index
      display()
    }
  )
  function showHandles(model = design) {
    const editing = page === 'edit' && tab === 'design' && site === 'forearm'
    viewer?.rings(
      editing ? model : undefined,
      side === 'Both' ? '' : first(),
      el('stack').hidden ? 0 : ring,
      !!checking
    )
  }
  function display() {
    if (live) return
    if (pieces.length && !checking) viewer?.update(design, pieces)
    const model = editing ?? design
    el('name').textContent = robot.name
    const no = String(robots.indexOf(robot) + 1).padStart(2, '0')
    pages.forEach((button, index) => button.setAttribute('aria-current', String(robots[index] === robot)))
    el('figure-ref').textContent = 'FM–' + no + '   /   REV. ' + String(robot.revision).padStart(2, '0')
    el('number').textContent = robot.id === 'breakwater' ? 'Advanced kit' : '3D print kit'
    el('piece-count').textContent =
      robot.plates.reduce((sum, p) => sum + p.keys.length, 0) + ' pieces · No glue'
    showUsage(el('print-time'), robot.files[format()])
    document.body.dataset.kit = robot.id
    el('summary').textContent =
      format() === '3mf' ? '3MF optimized for Bambu Studio · ZIP' : 'STL · Skeleton first + one-plate option'
    btn('undo').disabled = !!checking || !undo.length
    btn('redo').disabled = !!checking || !redo.length
    lockFiles(!!checking)
    el('resume').hidden = !previousDraft || JSON.stringify(previousDraft.design) === JSON.stringify(design)
    el('side').hidden = !pairs.includes(site)
    setChoice('side', side)
    select('parts').value = site
    const p = model.slots[first()]
    const mixed =
      pairs.includes(site) &&
      side === 'Both' &&
      JSON.stringify(model.slots[site + 'L']) !== JSON.stringify(model.slots[site + 'R'])
    const blocked = slotNames(site, side).some((k) => covered(model, k))
    el('covered').hidden = !blocked
    el('mixed').hidden = !mixed || blocked
    el('paint-label').textContent = p.tool ? 'Ring base color' : 'Part color'
    input('local-paint').setAttribute('aria-label', p.tool ? 'Ring base color' : 'Selected part color')
    select('scope').options[2].textContent =
      pairs.includes(site) && side === 'Both' ? 'Selected pair' : p.tool ? 'Full gauntlet' : 'Selected part'
    select('style').disabled = blocked
    input('local-paint').disabled = btn('inherit').disabled = blocked
    const arms = site === 'forearm' ? slotNames(site, side) : []
    const tools = arms.flatMap((key) => model.slots[key].tool ?? [])
    const allTools = tools.length > 0 && tools.length === arms.length
    el('tool-presets').hidden = !tools.length
    el('diver').hidden = !tools.length || robot.id === 'breakwater'
    el('restore-sleeve').textContent = tools.length > 1 ? 'Restore sleeves' : 'Restore sleeve'
    for (const name of caps) {
      const selected =
        allTools && tools.every((tool) => JSON.stringify(tool) === JSON.stringify(examples[name]))
      btn(name).setAttribute('aria-pressed', String(selected))
      btn(name).title = 'Replace the whole stack with the ' + name + ' preset'
    }

    el('stack').hidden = !p.tool || mixed
    if (p.tool && !mixed) {
      ring = Math.min(ring, p.tool.rings.length - 1)
      renderTool(p.tool, paint(model, first()), model.colors[1], model.colors[2], ring)
    }
    for (const name of ['tool', 'wrench'])
      el('style')
        .querySelector('option[value="' + name + '"]')
        ?.remove()
    if (site === 'hand') select('style').add(new Option('Wrench', 'wrench'))
    if (site === 'forearm') select('style').add(new Option('Tool stack', 'tool'))
    const outline = p.shape
    el('hand-tool').hidden = site !== 'hand'
    select('style').value = allTools ? 'tool' : mixed ? '' : p.wrist ? 'wrench' : outline ? 'sculpt' : p.kit
    el('outline').hidden = !outline || mixed || blocked
    if (outline && !mixed && !blocked) syncOutline(outline)
    else outlineKey = ''
    showHandles(model)
    showSelection(model)
    el('proof').hidden = !proof || !!checking
    if (proof)
      el('proof').textContent =
        'Fit checked · ' +
        (proof.L.poses + proof.R.poses) +
        ' poses · ' +
        Math.min(proof.L.gap, proof.R.gap).toFixed(3) +
        ' mm min gap'
    btn('plug-export').disabled = !!checking || packing
    btn('export').disabled = !!checking || packing || (blocked && select('scope').value === 'part')
    input('local-paint').value = paint(model, first())
    el('local-hex').textContent = mixed ? 'Mixed' : input('local-paint').value.toUpperCase()
    el('palette')
      .querySelectorAll('input')
      .forEach((picker, i) => (picker.value = model.colors[i]))
    el('export-note').textContent =
      select('scope').value === 'part'
        ? 'Single pieces download directly. Sets include separate color plates in a ZIP.'
        : select('scope').value === 'full'
          ? (select('export-type').value === '3mf' ? '3MF optimized for Bambu Studio. ' : '') +
            'Print the skeleton first, then the color plates. A one-plate option is included.'
          : 'Armor and tools grouped by color. Print without a second skeleton.'
  }
  async function commit(
    next: Design,
    rev = revision,
    source: 'edit' | 'undo' | 'redo' | 'load' | 'agent' | 'open' | 'link' = 'edit',
    saved?: SavedModel,
    name?: string
  ) {
    if (live) throw Error('Finish the slider adjustment first')
    validate(next, catalog)
    const agent = socket,
      originPage = page
    if (checking) {
      if (source !== 'load' && source !== 'link') throw Error('Please wait for the current fit check')
      checking.abort()
    }
    const job = new AbortController()
    checking = job
    editing = source === 'edit' ? next : undefined
    queued = undefined
    lockFiles(true)
    showHandles(next)
    if (source === 'agent') remoteCheck = job
    const pending = Object.values(next.slots).some((s) => s.shape || s.tool)
    // A cold worker can still be checking a valid preview after 43s.
    // MCP clients have their own shorter deadline.
    let expired = false
    const timer = window.setTimeout(
      () => {
        expired = true
        job.abort()
      },
      source === 'agent' ? 43000 : 120000
    )
    const badge = el('checking')
    badge.hidden = !pending
    el('proof').hidden = true
    badge.textContent = 'Building armor…'
    // A pasted link can reuse the last draft's verified meshes without
    // inheriting its autosave identity. build() rechecks the bundle and recipe.
    const localId =
      saved?.id ??
      (source === 'link' && previousDraft && JSON.stringify(previousDraft.design) === JSON.stringify(next)
        ? previousDraft.id
        : undefined)
    const waiting = window.setTimeout(() => {
      if (checking === job && !queued && pending)
        badge.textContent = 'Still checking fit… Downloads unlock when the checks pass.'
    }, 20000)
    let partialTimer: number | undefined
    const started = performance.now()
    function previewParts(parts: Piece[], partial = false) {
      clearTimeout(partialTimer)
      function draw() {
        if (!viewer || checking !== job || job.signal.aborted || originPage !== page || rev !== revision)
          return
        if (live || queued) return
        viewer.update(next, parts)
        el('loading').hidden = true
        badge.textContent = partial ? 'Adding custom armor…' : 'Preview · Checking walls and joint travel…'
      }
      // CAD can stream the preview before WebGL and the skeleton are ready.
      if (viewer) draw()
      else void studioTask.then(draw)
    }
    try {
      const meshes = await inventory(
        next,
        catalog,
        previewParts,
        job.signal,
        localId,
        source === 'link' && !pieces.length
          ? (parts) => {
              // Skip the intermediate frame on a fast connection.
              partialTimer = window.setTimeout(
                () => previewParts(parts, true),
                Math.max(0, 400 - (performance.now() - started))
              )
            }
          : undefined
      )
      if (checking !== job || job.signal.aborted) throw Error('Fit check cancelled')
      if (originPage !== page && source !== 'load') throw Error('Editor closed')
      assertRevision(rev, revision)
      if (source === 'agent' && (!agent || agent !== socket || agent.readyState !== 1))
        throw Error('Session ended')
      if (source === 'open' || source === 'link') {
        active = saved
        undo.length = redo.length = 0
        robot = robots.find((r) => r.id === next.base)!
      } else if (source !== 'load') {
        if (source === 'undo') {
          redo.push(design)
          undo.pop()
        } else {
          undo.push(design)
          if (undo.length > 60) undo.shift()
          if (source === 'redo') redo.pop()
          else redo.length = 0
        }
      }
      design = next
      pieces = meshes
      proof = meshes.checks
      revision++
      if (page === 'edit' && source !== 'load') {
        last = design
        try {
          save(name)
        } catch {
          report('Could not autosave. Download a design file to keep this change.')
        }
        if (source === 'agent' || source === 'edit')
          track('design_updated', design.base, { source: source === 'agent' ? 'agent' : 'editor' })
      }
      if (page === 'edit' && (source !== 'load' || last === design)) syncLink()
    } catch (error) {
      if (expired) error = new Error('Fit check timed out. Please retry.')
      if (checking === job && page === 'edit' && !queued) {
        outlineKey = ''
        report(error)
      }
      throw error
    } finally {
      clearTimeout(timer)
      clearTimeout(waiting)
      clearTimeout(partialTimer)
      if (remoteCheck === job) remoteCheck = undefined
      if (checking === job) {
        checking = undefined
        const followUp = queued
        editing = queued = undefined
        if (!live) badge.hidden = true
        if (followUp && page === 'edit' && originPage === page) {
          if (live) editing = followUp
          else void commit(followUp).catch(() => {})
        } else display()
      }
    }
  }
  function patch(edit: Partial<Edit> | Edit[], palette?: string[]) {
    try {
      endPreview()
      const edits = Array.isArray(edit) ? edit : [{ part: site, side, ...edit }]
      const next = change(editing ?? design, catalog, palette ? [] : edits, palette)
      if (editing && checking) {
        queued = editing = next
        el('checking').textContent = 'Changes queued · Checking fit…'
      } else if (checking) {
        throw Error('Please wait for the current fit check')
      } else {
        void commit(next).catch(() => {})
      }
      display()
    } catch (e) {
      outlineKey = ''
      display()
      report(e)
    }
  }
  function selectPart(name: Site, s: Side = 'Both') {
    const previous = first()
    site = name
    side = s
    if (focus && previous !== first()) viewer?.isolate(first())
    display()
  }
  function setAnimation(value: boolean) {
    animating = value
    animate.setAttribute('aria-checked', String(value))
    viewer?.animate(value)
    showModeNote()
  }
  function setPoseMode(value: boolean) {
    posing = value
    pressed(el('select-mode'), !posing)
    pressed(el('pose-mode'), posing)
    preset.hidden = animate.hidden = !posing
    if (!posing) setAnimation(false)
    viewer?.mode(posing || page !== 'edit')
    showModeNote()
  }
  function resetTools() {
    focus = bare = exploded = false
    setPoseMode(false)
    viewer?.expand(false)
    viewer?.skeleton(false)
    viewer?.guide(0)
    viewer?.isolate('')
    pressed(el('explode'), false)
    el('bare').setAttribute('aria-checked', 'false')
    el('bare').title = 'Hide armor to see the skeleton'
    el('focus').textContent = 'Focus'
  }
  function selectSlot(slot: string, index?: number, piece?: string) {
    const changedRing = index !== undefined && ring !== index
    if (index !== undefined) ring = index
    const part = sites.find((s) => slotNames(s).includes(slot))
    if (part) {
      const changed = tab !== 'design' || first() !== slot || (pairs.includes(part) && side === 'Both')
      const outline = el('outline')
      if (piece && (editing ?? design).slots[slot].shape) {
        if (part === 'head' && (piece === 'visor' || outline.dataset.section === '3')) {
          outline.dataset.site = part
          outline.dataset.section = piece === 'visor' ? '3' : '0'
          outline.dataset.panel = 'front'
          outlineKey = ''
        } else if (part === 'shin') {
          if (outline.dataset.site !== part) outline.dataset.section = '0'
          outline.dataset.site = part
          outline.dataset.panel = piece.includes('back') ? 'back' : 'front'
          outlineKey = ''
        }
      }
      if (tab !== 'design') switchTab('design')
      selectPart(part, slot.endsWith('L') ? 'Left' : slot.endsWith('R') ? 'Right' : 'Both')
      if (changed || changedRing || piece === 'visor') el('editor').scrollTop = 0
    }
  }
  const studioTask = import('./studio')
    .then(({ studio }) =>
      studio(
        el('studio'),
        selectSlot,
        (slot, tool) => patch({ part: 'forearm', side: slot.endsWith('L') ? 'Left' : 'Right', tool }),
        Object.fromEntries(robots.map((r) => [r.id, r.filaments])),
        () => {
          preset.value = ''
          animate.disabled = true
          setAnimation(false)
        }
      )
    )
    .then((v) => {
      viewer = v
      // The controls can be used while the frame is still loading.
      setPoseMode(posing)
      if (preset.value !== 'stand') v.pose(preset.value as PoseName)
      if (exploded) v.expand(true)
      if (bare) v.skeleton(true)
      if (focus) v.isolate(first())
      if (animating) v.animate(true)
      display()
    })
    .catch((e) => {
      el('loading').textContent = '3D preview unavailable. You can still download the kit.'
      console.warn(e)
    })
  function switchTab(t: string) {
    tab = t
    showHandles(editing ?? design)
    showSelection()
    for (const name of ['design', 'mcp']) {
      el(name).hidden = name !== tab
      pressed(el(name + '-tab'), name === tab)
    }
  }
  function stop() {
    remoteCheck?.abort()
    if (socket) {
      socket.onclose = null
      socket.close()
      socket = undefined
    }
    activity('Session off')
    el('connected').hidden = true
    input('mcp-url').value = ''
    btn('connect').textContent = 'Start session'
    el('dot').classList.remove('on')
  }
  function activity(message: string, url?: string) {
    el('activity').textContent = message
    if (url) {
      track('mcp_session_started', design.base)
      input('mcp-url').value = url
      el('connected').hidden = false
      el('dot').classList.add('on')
    } else if (message === 'Disconnected' && socket) stop()
  }
  for (const panel of document.querySelectorAll('[data-materials]')) {
    const heading = (name: string) => {
      const label = document.createElement('h4')
      label.className = 'caption'
      label.textContent = name
      panel.append(label)
    }
    heading('Skeleton')
    for (const [title, body] of frameMaterials) {
      const row = document.createElement('p')
      const label = document.createElement('b')
      label.textContent = title + '. '
      row.append(label, body)
      panel.append(row)
    }
    heading('Armor')
    const tip = document.createElement('p')
    tip.textContent = filamentTip
    panel.append(tip)
  }
  const sheets = manual((value) => viewer?.guide(value))
  function guide(auto: boolean) {
    const file = format(),
      other = file === '3mf' ? 'stl' : '3mf'
    const info = confirmed(robot) ? 'Print tested' : 'Model checked · Physical fit unconfirmed'
    el('guide-robot').textContent = robot.name + ' / ' + (file === '3mf' ? 'Bambu 3MF' : 'STL')
    const [tip, ...steps] = armGuide[robot.id]
    el('tool-assembly').replaceChildren(
      ...steps.map((line, i) => {
        const row = document.createElement('p')
        if (i === 0) {
          const heading = document.createElement('b')
          heading.textContent = 'A · Arms '
          row.append(heading)
        }
        row.append(line)
        return row
      })
    )
    const finish =
      robot.id === 'breakwater'
        ? 'Use orange and cream silk, matte black, translucent aqua, and pearlescent teal for the frame and cannon.'
        : robot.id === 'prism'
          ? 'Use navy–teal silk for the shells and core plug, metallic copper for the frame, visor, center ring and accelerator.'
          : 'Use white silk for armor, black for the frame, wrench, hips and boots, and orange for the visor.'
    el('finish-tip').textContent = finish + ' ' + tip
    el('guide-title').textContent = auto ? 'Build your robot' : 'Build guide'
    el('guide-status').textContent = auto
      ? 'Your ZIP should download automatically.'
      : robot.plates.length + ' numbered plates · One-plate alternative included'
    for (const [id, ext] of [
      ['again', file],
      ['other', other],
    ]) {
      const a = link(id)
      a.onclick = (e) =>
        track('download_requested', robot.id, {
          format: ext,
          scope: 'full',
          source: e.isTrusted ? 'manual' : 'automatic',
        })
      a.href = '/kits/' + robot.id + '/' + zipName(ext)
      a.download = 'PrintMyToy-' + robot.name + '-r' + robot.revision + '-' + ext.toUpperCase() + '.zip'
      if (id === 'other') a.textContent = 'Get ' + (ext === '3mf' ? 'Bambu 3MF' : 'STL')
      else
        a.querySelector('span')!.textContent = auto
          ? 'Download again'
          : 'Get ' + (ext === '3mf' ? 'Bambu 3MF' : 'STL')
    }
    el('slice-advice').hidden = true
    const key = robot.files[file]
    const measured = showUsage(el('guide-times'), key, true)
    el('estimate').textContent = (measured ? 'A1 · PLA · 0.4 mm nozzle · ' : '') + info
    fetch('/kits/slice-report.json')
      .then((r) => r.json())
      .then((data) => {
        if (key !== robot.files[format()] || !data[key]) return
        el('slice-advice').hidden = !Object.values(robot.files).some((hash) => data[hash]?.warning)
        el('slice-advice').textContent =
          'Bambu Studio flagged a possible floating region. Check the hip panels and breakaway webs in the sliced preview before printing.'
      })
      .catch(() => {})
    el('guide-settings').textContent =
      file === '3mf'
        ? 'These 3MF files are optimized for Bambu Studio. Open each plate as a project to keep the settings for each part.'
        : 'Use 0.20 mm layers, 6 walls, 15% gyroid infill, Arachne, random seams, a 25 mm/s first layer, 50 mm/s outer walls and 25 mm/s bridges.'
    if (auto) link('again').click()
  }
  function go(to: string, auto = false, push = true, restoringLink = false) {
    if (page === 'edit' && to !== 'edit') {
      endPreview()
      stop()
      previousDraft = backup()
    }
    if (to !== page) {
      queued = undefined
      checking?.abort()
    }
    page = to
    document.title =
      (page === 'home' ? '' : page === 'edit' ? 'Customize · ' : 'Build guide · ') +
      'Filamech Armor System · printmytoy.app'
    document.body.dataset.page = page
    if (push)
      history.pushState(
        {},
        '',
        (page === 'home' ? '/' : page === 'guide' ? '/print' : '/customize') +
          '?robot=' +
          robot.id +
          '&format=' +
          format()
      )
    track('$pageview', robot.id)
    for (const id of ['identity', 'home-controls']) el(id).hidden = page !== 'home'
    for (const id of ['editor', 'edit-tools', 'library']) el(id).hidden = page !== 'edit'
    el('guide').hidden = page !== 'guide'
    el('guide-btn').hidden = el('fullscreen').hidden = page !== 'home'
    el('back').hidden = page === 'home'
    el('editor').scrollTop = el('guide').scrollTop = 0
    resetTools()
    sheets(page === 'guide' ? robot : undefined)
    if (page === 'guide') guide(auto)
    if (page === 'edit') {
      switchTab(tab)
      if (last && !restoringLink) commit(last, revision, 'load').catch(report)
    } else if (last && design === last) commit(fresh(robot), revision, 'load').catch(report)
    display()
  }
  async function openShared(code: string) {
    const href = location.href
    try {
      const next = fromCode(code, catalog)
      const id = history.state?.modelId
      const saved = id
        ? shelf?.list().find((item) => item.id === id && JSON.stringify(item.design) === JSON.stringify(next))
        : undefined
      await commit(next, revision, 'link', saved)
    } catch (error) {
      if (page !== 'edit' || location.href !== href) return
      // Bad links and failed checks must never replace a saved model.
      if (!pieces.length) await commit(design, revision, 'load')
      if (page !== 'edit' || location.href !== href) return
      syncLink()
      report('Could not open shared robot. ' + (error instanceof Error ? error.message : String(error)))
    }
  }
  function route(initial = false) {
    const q = new URLSearchParams(location.search)
    select('format').value = q.get('format') === 'stl' ? 'stl' : '3mf'
    const code = sharedCode(new URL(location.href))
    if (code !== null) {
      go('edit', false, false, true)
      return openShared(code)
    }
    const target = robots.find((r) => r.id === q.get('robot')) ?? robots[0]
    if (target !== robot) {
      robot = target
      active = undefined
      last = undefined
      undo.length = redo.length = 0
      commit(fresh(robot), revision, 'load').catch(report)
    }
    const isPrint = location.pathname === '/print'
    go(
      isPrint ? 'guide' : location.pathname === '/customize' ? 'edit' : 'home',
      initial &&
        isPrint &&
        q.has('format') &&
        performance
          .getEntriesByType('navigation')
          .every((e) => (e as PerformanceNavigationTiming).type === 'navigate'),
      false
    )
  }
  window.onpopstate = () => {
    route()?.catch(report)
  }
  btn('about').onclick = () => {
    const title = el('invitation-title')
    title.focus({ preventScroll: true })
    title.closest('footer')!.scrollIntoView({ block: 'start' })
  }
  for (const button of document.querySelectorAll<HTMLElement>('[data-go]'))
    button.onclick = () => go(button.dataset.go!)
  for (const r of robots) select('style').add(new Option(r.name, r.id))
  select('style').add(new Option('Custom outline', 'sculpt'))
  const option = new Option('Mixed', '')
  option.disabled = true
  select('style').add(option, 0)
  for (const part of sites) select('parts').add(new Option(labels[part], part))
  select('parts').onchange = () => {
    selectPart(select('parts').value as Site)
    el('editor').scrollTop = 0
  }
  controls('side', [...sides], (s) => selectPart(site, s as Side))
  function installTool(name: (typeof caps)[number]) {
    ring = name === 'wrench' ? 0 : jetIndex
    patch({ tool: examples[name] })
  }
  for (const name of caps)
    on(name, () => {
      if (btn(name).getAttribute('aria-pressed') !== 'true') installTool(name)
    })
  on('hand-tool', () => selectPart('forearm', side))
  on('restore-sleeve', () => patch(sleeveEdits(editing ?? design, side, [...undo, design])))
  async function diver(source: 'load' | 'edit') {
    const rev = revision
    const kit = robots.find((r) => r.id === 'breakwater')!
    await commit(fresh(kit), rev, source === 'edit' ? 'open' : source, undefined, 'Breakwater')
    last = design
    if (source === 'load') {
      robot = kit
      syncLink()
      display()
    }
    ring = jetIndex
    selectPart('forearm', 'Left')
    choosePose('stand')
  }
  on('diver', () => diver('edit'))
  el('style').onchange = () => {
    const value = select('style').value
    if (value === 'tool') return installTool('cannon')
    if (value === 'wrench') return patch({ wrist: 'wrench' })
    if (value === 'sculpt') return patch({ shape: { dimensions: {} } })
    patch({ kit: value })
  }
  for (const [i, name] of colors.entries()) {
    const label = document.createElement('label'),
      picker = document.createElement('input')
    picker.type = 'color'
    label.append(picker, name)
    el('palette').append(label)
    picker.onchange = () => {
      const palette = (editing ?? design).colors.slice()
      palette[i] = picker.value
      patch({}, palette)
    }
  }
  input('local-paint').onchange = () => patch({ color: input('local-paint').value })
  on('inherit', () => patch({ color: null }))
  on('undo', () => undo.length && commit(undo.at(-1)!, revision, 'undo'))
  on('redo', () => redo.length && commit(redo.at(-1)!, revision, 'redo'))
  on('save', () => download(new Blob([JSON.stringify(design, null, 2)]), 'design.json'))
  on('open', () => input('file').click())
  input('file').onchange = async () => {
    const file = input('file').files?.[0]
    input('file').value = ''
    if (!file) return
    try {
      if (file.size > 32000) throw Error('Design too large')
      await commit(
        JSON.parse(await file.text()),
        revision,
        'open',
        undefined,
        file.name.replace(/\.json$/i, '')
      )
    } catch (e) {
      report(e)
    }
  }
  on('resume', () => previousDraft && commit(previousDraft.design, revision, 'open', previousDraft))
  on('library', () =>
    modelDialog(
      catalog,
      shelf,
      design,
      robot.name,
      active,
      (name, copy) => {
        const saved = save(name, copy)
        syncLink()
        display()
        return saved
      },
      (next, item) => commit(next, revision, 'open', item, item?.name),
      () => {
        previousDraft = backup()
        display()
      }
    )
  )
  on('design-tab', () => switchTab('design'))
  on('mcp-tab', () => switchTab('mcp'))
  on('connect', () => {
    if (socket) return stop()
    el('connect').textContent = 'Disconnect'
    activity('Connecting…')
    socket = connect(
      catalog,
      () => ({ design, revision, checks: proof }),
      (next, rev) => commit(next, rev, 'agent'),
      activity,
      (view) => {
        if (!viewer) throw Error('3D viewer unavailable')
        return viewer.snapshot(view)
      }
    )
  })
  for (const id of ['config', 'copy'])
    on(id, async () => {
      const url = input('mcp-url').value
      await navigator.clipboard.writeText(
        id === 'copy' ? url : JSON.stringify({ mcpServers: { printmytoy: { type: 'http', url } } }, null, 2)
      )
      report('Copied')
    })
  function choosePose(name: PoseName) {
    focus = false
    el('focus').textContent = 'Focus'
    preset.value = name
    animate.disabled = false
    viewer?.pose(name)
    showModeNote()
  }
  preset.onchange = () => choosePose(preset.value as PoseName)
  on('animate', () => setAnimation(!animating))
  matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', (e) => {
    if (e.matches) setAnimation(false)
  })
  on('reset', () => {
    setAnimation(false)
    choosePose('stand')
  })
  on('wave', () => choosePose('wave'))
  on('stride', () => choosePose('stride'))
  on('focus', () => {
    focus = !focus
    el('focus').textContent = focus ? 'Full robot' : 'Focus'
    viewer?.isolate(focus ? first() : '')
  })
  on('explode', () => {
    exploded = !exploded
    pressed(el('explode'), exploded)
    viewer?.expand(exploded)
    showModeNote()
  })
  on('bare', () => {
    bare = !bare
    el('bare').setAttribute('aria-checked', String(bare))
    viewer?.skeleton(bare)
    showModeNote()
    el('bare').title = bare ? 'Show armor' : 'Hide armor to see the skeleton'
  })
  on('pose-mode', () => setPoseMode(true))
  on('select-mode', () => setPoseMode(false))
  on('fullscreen', () =>
    document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()
  )
  async function chooseRobot(index: number) {
    const next = robots[(index + robots.length) % robots.length]
    if (next === robot || checking) return
    await commit(fresh(next), revision, 'load')
    robot = next
    active = undefined
    last = undefined
    undo.length = redo.length = 0
    history.replaceState({}, '', '/?robot=' + robot.id + '&format=' + format())
    track('robot_selected', robot.id)
    display()
  }
  on('prev', () => chooseRobot(robots.indexOf(robot) - 1))
  on('next', () => chooseRobot(robots.indexOf(robot) + 1))
  const pages = robots.map((kit, index) => {
    const button = document.createElement('button')
    button.setAttribute('aria-label', 'Show ' + kit.name)
    button.title = kit.name
    button.onclick = () => void chooseRobot(index).catch(report)
    el('robot-pages').append(button)
    return button
  })
  select('format').onchange = () => {
    history.replaceState({}, '', '/?robot=' + robot.id + '&format=' + format())
    track('format_selected', robot.id, { format: format() })
    display()
  }
  on('share', () => {
    if (page === 'edit' && (checking || live || queued || editing || viewer?.dragging))
      return report('Finish editing and wait for the fit check before sharing.')
    shareRobot(page, robot, design)
  })
  on('print', () => {
    track('print_requested', robot.id, { format: format() })
    go('guide', true)
  })
  select('scope').onchange = () => {
    const full = select('scope').value === 'full'
    select('export-type').options[0].disabled = !full
    if (!full && select('export-type').value === '3mf') select('export-type').value = 'stl'
    display()
  }
  select('export-type').onchange = display
  on('export', () => exportParts(select('scope').value, select('export-type').value))
  on('plug-export', () => exportParts('bell-plug', 'stl'))
  function exportParts(scope: string, format: string) {
    const base = design.base
    if (live || checking || viewer?.dragging) throw Error('Finish editing and wait for fit checks')
    const selected =
      scope === 'bell-plug'
        ? pieces.filter((p) => slotNames(site, side).includes(p.slot) && p.key.startsWith('bell_plug_'))
        : scope === 'part'
          ? pieces.filter((p) => slotNames(site, side).includes(p.slot))
          : scope === 'armor'
            ? pieces.filter(
                (p) => !p.slot.startsWith('hand') || design.slots[p.slot].shape || design.slots[p.slot].wrist
              )
            : pieces
    if (!selected.length) throw Error('Wait for the robot to load')
    const parts = [
      ...(scope === 'full' ? frameParts(catalog, design) : []),
      ...selected.map(({ mesh, ...p }) => p),
    ]
    const worker = new Worker(new URL('./export.worker.ts', import.meta.url), { type: 'module' })
    packing = true
    btn('plug-export').disabled = btn('export').disabled = true
    el('export-note').textContent = 'Packing ' + parts.length + ' pieces…'
    function finish() {
      worker.terminate()
      packing = false
      display()
    }
    worker.onerror = () => {
      finish()
      report('Could not pack this kit')
    }
    worker.onmessage = ({ data }) => {
      finish()
      if (data.error) return report(data.error)
      const fileName =
        'PrintMyToy-' + scope + (data.archive ? '-' + format.toUpperCase() + '.zip' : '.' + format)
      download(new Blob([data.out]), fileName)
      track('download_requested', base, { format, scope, source: 'editor' })
      report('Download requested · ' + fileName)
    }
    worker.postMessage({
      parts,
      format,
      base: design.base,
      labels: robot.filaments,
      design: JSON.stringify(design, null, 2),
    })
  }
  const shared = route(true)
  await Promise.all([studioTask, shared ?? commit(design, revision, 'load')])
  el('loading').hidden = !!viewer
  if (!shared && page === 'edit' && new URLSearchParams(location.search).get('example') === 'breakwater')
    await diver('load').catch(report)
}
start().catch((e) => {
  el('loading').textContent = 'Could not load the robot. Reload to retry.'
  report(e)
})
