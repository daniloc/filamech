import type { Design, Robot } from './design'
import { publicLink } from './links.ts'
import { cardForUrl, cardPath } from './cards.ts'

function showLink(title: string, note: string, url: string) {
  const dialog = document.getElementById('link-sheet') as HTMLDialogElement
  const field = document.getElementById('link-value') as HTMLInputElement
  const preview = document.getElementById('link-preview') as HTMLImageElement
  const copy = document.getElementById('copy-share') as HTMLButtonElement
  const label = copy.querySelector('span')!
  const status = document.getElementById('copy-status')!
  document.getElementById('link-heading')!.textContent = title
  document.getElementById('link-note')!.textContent = note
  status.textContent = ''
  label.textContent = 'Copy link'
  field.value = url
  field.onclick = () => field.select()
  const frame = document.getElementById('preview-frame')!
  copy.hidden = frame.hidden = false
  {
    const card = cardForUrl(new URL(url))
    preview.alt = card.alt
    preview.hidden = true
    const loading = frame.querySelector('span')!
    loading.hidden = false
    preview.onload = () => {
      preview.hidden = false
      loading.hidden = true
    }
    preview.onerror = () => {
      preview.onerror = null
      preview.src = cardPath(card.key)
      status.textContent = 'Showing the base kit. Your link still includes your design.'
    }
    preview.src = card.image
  }
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(url)
      if (dialog.open && field.value === url) {
        label.textContent = 'Copied!'
        status.textContent = 'Link copied to clipboard.'
      }
    } catch {
      if (!dialog.open || field.value !== url) return
      field.focus()
      field.select()
      status.textContent = 'Link selected. Use your device’s Copy command.'
    }
  }
  dialog.showModal()
  copy.focus()
}

export function shareLink(page: string, robot: string, design: Design, origin: string) {
  if (page === 'edit') return publicLink(design, origin)
  // The format parameter on /print starts a download. Never send it to a recipient.
  const url = new URL(page === 'guide' ? '/print' : '/', origin)
  url.searchParams.set('robot', robot)
  return url.href
}

export function shareRobot(page: string, robot: Robot, design: Design) {
  const url = shareLink(page, robot.id, design, location.origin)
  const title =
    page === 'edit' ? 'Share your design' : page === 'guide' ? 'Share the build guide' : 'Share ' + robot.name
  const note =
    page === 'edit' && new URL(url).hash
      ? 'Preview shows the base kit. This longer link opens your full design.'
      : page === 'edit'
        ? 'Anyone with this link can open and edit a copy of your robot.'
        : page === 'guide'
          ? 'Opens the illustrated guide without starting a download.'
          : 'Opens ' + robot.name + ' to pose, customize or print.'
  showLink(title, note, url)
}
