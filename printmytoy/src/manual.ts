import type { Robot } from './design.ts'

export function manual(stage: (value: number) => void) {
  const el = (id: string) => document.getElementById(id)!
  const figure = el('figure') as HTMLImageElement
  const detail = el('detail') as HTMLDialogElement
  const steps = [...document.querySelectorAll<HTMLElement>('#instructions .step')]
  const tabs = [...document.querySelectorAll<HTMLButtonElement>('#sheets button')]
  const titles = ['Print layout', 'Support removal', 'Frame assembly', 'Armor assembly']
  const descriptions = [
    'The first plate with the skeleton and both fists beside the finished robot.',
    'Peel the raised tab outward to the left, away from the ball. Twist the web off the raised peg, keeping both prongs.',
    'Arms and legs extend horizontally with the open cups facing inward. Press straight onto the balls, then swing the limbs down. Turn the waist a quarter turn to lock.',
    'Exploded views showing the order for fitting gauntlets, chest, leg panels and visor.',
  ]
  const stills = steps.map((step, i) => {
    const image = document.createElement('img')
    image.alt = descriptions[i]
    step.querySelector('h3')!.after(image)
    return image
  })
  const reduced = matchMedia('(prefers-reduced-motion: reduce)')
  let motion = !reduced.matches,
    current = 0,
    base = ''
  function draw() {
    const animated = motion && current === 1
    figure.src = animated ? base + 'motion.svg' : stills[current].src
    figure.alt = descriptions[current]
    el('motion').hidden = current !== 1
    el('motion').textContent = animated ? 'Still drawing' : 'Play animation'
  }
  reduced.onchange = () => {
    motion = !reduced.matches
    if (base) draw()
  }
  el('motion').onclick = () => {
    mode(false)
    motion = !motion
    draw()
  }
  function mode(live: boolean, value = current === 2 ? 1 : 3) {
    el('surface').classList.toggle('live', live)
    el('guide-view').querySelector('span')!.textContent = live ? 'Drawings' : '3D view'
    stage(live ? value : 0)
  }
  function select(i: number) {
    if (!steps[i]) return
    current = i
    el('figure-title').textContent = '0' + (i + 1) + '  /  ' + titles[i]
    for (const [n, step] of steps.entries()) {
      step.hidden = n !== i
      tabs[n].setAttribute('aria-pressed', String(n === i))
    }
    el('previous-step').hidden = i === 0
    el('next-step').hidden = i === steps.length - 1
    el('step-actions').querySelector<HTMLElement>('[data-go]')!.hidden = i !== steps.length - 1
    el('guide').scrollTop = 0
    mode(false)
    draw()
  }
  el('drawing').onclick = () => {
    const img = detail.querySelector('img')!
    img.src = figure.src
    img.alt = figure.alt
    detail.showModal()
    img.parentElement!.scrollTo(0, 0)
  }
  detail.onclose = () => detail.querySelector('img')!.removeAttribute('src')
  el('print-guide').onclick = () => window.print()
  el('guide-view').onclick = () => mode(!el('surface').classList.contains('live'))
  el('next-step').onclick = () => select(current + 1)
  el('previous-step').onclick = () => select(current - 1)
  for (const [i, tab] of tabs.entries()) tab.onclick = () => select(i)
  for (const button of document.querySelectorAll<HTMLElement>('[data-stage]'))
    button.onclick = () => mode(true, Number(button.dataset.stage))
  return (robot?: Robot) => {
    el('manual').hidden = !robot
    el('surface').classList.remove('live')
    if (!robot) {
      detail.close()
      figure.removeAttribute('src')
      base = ''
      return
    }
    base = '/kits/' + robot.id + '/guide-'
    for (const [i, image] of stills.entries()) image.src = base + (i + 1) + '.svg'
    select(0)
  }
}
