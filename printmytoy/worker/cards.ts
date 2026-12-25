import { cardLifetime } from './card-cache'
import { cardForUrl, previewCode, previewPath } from '../src/cards'
import { fromCode } from '../src/links'
import type { Catalog } from '../src/design'

type Bindings = { ASSETS: Fetcher; ARMOR?: DurableObjectNamespace }
const pending = new Map<string, ReturnType<typeof render>>()

async function render(url: URL, code: string, env: Bindings) {
  const catalog = await env.ASSETS.fetch(new URL('/kits/catalog.json', url)).then((r) => r.json<Catalog>())
  const design = fromCode(code, catalog)
  const init = {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(design),
    // A cold container starts before the renderer's own 80-second ceiling.
    // The share dialog keeps Copy link active throughout this request.
    signal: AbortSignal.timeout(100000),
  }
  let image: Response
  if (env.ARMOR) image = await env.ARMOR.getByName('cards').fetch('http://container/card', init)
  else if (['localhost', '127.0.0.1'].includes(url.hostname))
    image = await fetch('http://127.0.0.1:8798/card', init)
  else throw Error('Renderer unavailable')
  if (!image.ok || image.headers.get('Content-Type') !== 'image/jpeg') throw Error('No preview')
  const expires = Number(image.headers.get('X-Card-Expires')) || Date.now() + cardLifetime * 1000
  const maxAge = Math.max(0, Math.floor((expires - Date.now()) / 1000))
  return {
    bytes: await image.arrayBuffer(),
    headers: { 'Content-Type': 'image/jpeg', 'Cache-Control': 'public, max-age=' + maxAge },
  }
}
export async function designCard(url: URL, env: Bindings) {
  const code = previewCode(url)
  if (!code) return new Response(null, { status: 400 })
  const key = new URL(previewPath + '?design=' + code, url).href
  const hit = await caches.default.match(key)
  if (hit) return hit
  let work = pending.get(key)
  if (!work) {
    work = render(url, code, env)
      .then(async (image) => {
        await caches.default.put(key, new Response(image.bytes, { headers: image.headers })).catch(() => {})
        return image
      })
      .finally(() => pending.delete(key))
    pending.set(key, work)
  }
  try {
    const { bytes, headers } = await work
    return new Response(bytes, { headers })
  } catch {
    // A rejected design or a cold renderer must not break the editor link.
    const fallback = await env.ASSETS.fetch(new URL('/cards/filamech.jpg', url))
    return new Response(fallback.body, {
      headers: { 'Content-Type': 'image/jpeg', 'Cache-Control': 'no-store', 'X-Card-Fallback': '1' },
    })
  }
}
export async function socialPage(url: URL, env: Bindings) {
  const html = await env.ASSETS.fetch(new URL('/', url))
  if (!html.ok) return html
  const card = cardForUrl(url)
  const image = new URL(card.image, url).href
  const tags: Record<string, string> = {
    'og:type': 'website',
    'og:site_name': 'Filamech Armor System',
    'og:title': card.title,
    'og:description': card.description,
    'og:url': new URL(card.path, url).href,
    'og:image': image,
    'og:image:type': 'image/jpeg',
    'og:image:width': '1200',
    'og:image:height': '630',
    'og:image:alt': card.alt,
    'twitter:card': 'summary_large_image',
    'twitter:title': card.title,
    'twitter:description': card.description,
    'twitter:image': image,
    'twitter:image:alt': card.alt,
  }
  const meta = Object.entries(tags)
    .map(([key, v]) => {
      const attr = key.startsWith('og:') ? 'property' : 'name'
      const content = v.replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;')
      return '<meta ' + attr + '="' + key + '" content="' + content + '">'
    })
    .join('\n')
  const response = new HTMLRewriter()
    .on('title', {
      element(e) {
        e.setInnerContent(card.title)
      },
    })
    .on('meta[name="description"]', {
      element(e) {
        e.setAttribute('content', card.description)
        e.after(meta, { html: true })
      },
    })
    .transform(html)
  response.headers.delete('ETag')
  response.headers.set('Cache-Control', 'no-store')
  return response
}
