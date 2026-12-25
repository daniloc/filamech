import estimates from './print-times.json' with { type: 'json' }

type Usage = { seconds: number; grams: number }
type Estimates = { plates: Usage[]; alternative: Usage }
const byFile: Record<string, Estimates> = estimates

// Count all numbered plates, including the interchangeable fists. The
// single-color alternative is a separate print, never part of this total.
export function buildUsage({ plates, alternative }: Estimates) {
  const total = plates.reduce(
    (sum, p) => ({ seconds: sum.seconds + p.seconds, grams: sum.grams + p.grams }),
    { seconds: 0, grams: 0 }
  )
  return { starter: plates[0], total, alternative }
}

export function showUsage(element: HTMLElement, digest: string, guide = false) {
  const estimate = byFile[digest]
  element.hidden = !estimate
  if (!estimate) return false
  const { starter, total, alternative } = buildUsage(estimate)
  element.title =
    'Estimated print time and filament on a Bambu Lab A1 with PLA and a 0.4 mm nozzle. The full build includes the skeleton.'
  function row(name: string, { seconds, grams }: Usage) {
    const label = document.createElement('b')
    label.textContent = name
    const minutes = Math.round(seconds / 60)
    const time = document.createElement('time')
    time.dateTime = 'PT' + minutes + 'M'
    time.textContent = Math.floor(minutes / 60) + 'h ' + (minutes % 60) + 'm'
    const weight = document.createElement('strong')
    weight.textContent = grams.toFixed(1) + ' g'
    weight.setAttribute('aria-label', grams.toFixed(1) + ' grams of filament')
    return [label, document.createElement('span'), time, weight]
  }
  element.replaceChildren(
    ...row(guide ? '01 Skeleton' : 'First play · Skeleton', starter),
    ...row('Full build', total),
    ...(guide ? row('One-plate option', alternative) : [])
  )
  return true
}
