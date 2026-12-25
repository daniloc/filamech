// Browser engines disagree on when to emit change (and emit it on every
// repeated arrow key). End a gesture once, even when it returns to its start.
export function liveSlider(input: HTMLInputElement, preview: () => void, apply: () => void) {
  let held = false,
    dirty = false
  function finish() {
    held = false
    if (!dirty) return
    dirty = false
    apply()
  }
  input.onpointerdown = (event) => {
    if (!event.isPrimary || event.button !== 0) return
    held = true
    input.setPointerCapture(event.pointerId)
  }
  input.onkeydown = (event) => {
    if (/^(Arrow(Up|Down|Right|Left)|Home|End|PageUp|PageDown)$/.test(event.key)) held = true
  }
  input.oninput = () => {
    dirty = true
    preview()
  }
  input.onchange = () => {
    if (!held) finish()
  }
  input.onpointerup = input.onpointercancel = input.onlostpointercapture = finish
  input.onkeyup = input.onblur = finish
}

// Keep every stop, with round intermediate labels far enough apart for a phone.
// Work in integer steps so a 0.1 mm scale can cross zero without rounding drift.
export function ruler(lo: number, hi: number, step: number) {
  const start = Math.round(lo / step)
  const count = Math.round((hi - lo) / step)
  const space = Math.ceil(count / (step === 1 ? 4 : 5))
  const stride = [1, 2, 5, 10, 20, 25, 50, 100].find((s) => s >= space) ?? space
  return Array.from({ length: count + 1 }, (_, i) => {
    if (i && i !== count && (i < space || count - i < space || (start + i) % stride)) return ''
    return String(Math.round((start + i) * step * 10) / 10)
  })
}

export function measureControl(id: string, label: string, unit: 'mm' | '%', name: string) {
  const root = document.createElement('div')
  const head = document.createElement('div')
  const caption = document.createElement('label')
  const scale = document.createElement('span')
  const track = document.createElement('div')
  const input = document.createElement('input')
  const output = document.createElement('output')
  const number = document.createElement('strong')
  const suffix = document.createElement('span')
  const step = unit === '%' ? 1 : 0.1

  root.className = 'measure'
  head.className = 'measure-head'
  caption.htmlFor = input.id = id
  caption.textContent = label
  scale.className = 'measure-scale'
  scale.setAttribute('aria-hidden', 'true')
  track.className = 'measure-track'
  input.type = 'range'
  input.step = String(step)
  input.setAttribute('aria-label', name)
  output.htmlFor.add(id)
  suffix.textContent = unit
  output.append(number, suffix)

  function arrow(direction: number) {
    const button = document.createElement('button')
    button.type = 'button'
    button.setAttribute('aria-label', (direction < 0 ? 'Decrease ' : 'Increase ') + name)
    button.onclick = () => {
      input.stepUp(direction)
      input.dispatchEvent(new Event('input', { bubbles: true }))
      input.dispatchEvent(new Event('change', { bubbles: true }))
    }
    return button
  }
  const less = arrow(-1)
  const more = arrow(1)
  head.append(caption)
  track.append(less, input, output, scale, more)
  root.append(head, track)

  // Put each tick at the same position as its native range stop. Only
  // rebuild when a neighboring dimension changes the available travel.
  function drawScale(lo: number, hi: number) {
    const labels = ruler(lo, hi, step)
    const ticks = labels.map((label, i) => {
      const tick = document.createElement('span')
      tick.style.left = (labels.length > 1 ? (100 * i) / (labels.length - 1) : 50) + '%'
      tick.textContent = label
      return tick
    })
    scale.replaceChildren(...ticks)
    input.setAttribute('aria-description', lo + ' to ' + hi + ' ' + unit + ', step ' + step)
  }

  function refresh(value: number, lo: number, hi: number) {
    if (input.min !== String(lo) || input.max !== String(hi)) {
      input.min = String(lo)
      input.max = String(hi)
      drawScale(lo, hi)
    }
    input.value = String(value)
    input.disabled = lo === hi
    less.disabled = value <= lo
    more.disabled = value >= hi
    number.textContent = value.toFixed(step === 1 ? 0 : 1)
    input.setAttribute('aria-valuetext', number.textContent + ' ' + unit)
    scale.querySelector('.current')?.classList.remove('current')
    scale.children[Math.round((value - lo) / step)]?.classList.add('current')
    const progress = hi === lo ? 0 : (value - lo) / (hi - lo)
    track.style.setProperty('--progress', String(progress))
  }
  return { root, head, input, refresh }
}
