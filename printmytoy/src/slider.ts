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
