import { gzipSync, gunzipSync, strFromU8, strToU8 } from 'fflate'
import { validate, type Design, type Catalog } from './design.ts'

const prefix = 'PMT1.'
const maxBytes = 32000
const encode = (data: Uint8Array) =>
  btoa(String.fromCharCode(...data))
    .replaceAll('+', '-')
    .replaceAll('/', '_')
    .replace(/=+$/, '')
export function modelCode(design: Design) {
  const bytes = strToU8(JSON.stringify(design))
  if (bytes.length > maxBytes) throw Error('Design too large')
  return prefix + encode(gzipSync(bytes, { level: 9, mtime: 0 }))
}
// Share only the portable recipe. Never inherit an example, session or
// unrelated query parameters from the sender's current location.
export function modelLink(design: Design, origin: string) {
  const url = new URL('/customize', origin)
  url.searchParams.set('robot', design.base)
  url.hash = 'design=' + modelCode(design)
  return url.href
}
// Keep local autosave URLs in the fragment. An explicit share uses a query
// so crawlers can request its exact card. Oversize designs retain a working
// fragment link and the standard editor card.
export const maxPreviewCode = 8000
export function publicLink(design: Design, origin: string) {
  const url = new URL(modelLink(design, origin))
  const code = sharedCode(url)!
  if (code.length <= maxPreviewCode) {
    url.hash = ''
    url.searchParams.set('design', code)
  }
  return url.href
}
export function sharedCode(url: URL) {
  if (url.pathname !== '/customize') return null
  return url.searchParams.get('design') ?? new URLSearchParams(url.hash.slice(1)).get('design')
}
export function fromCode(input: string, catalog: Catalog) {
  let code = input.replace(/\s/g, '')
  if (/^https?:\/\//i.test(code)) {
    try {
      code = sharedCode(new URL(code)) ?? ''
    } catch {
      code = ''
    }
    if (!code) throw Error('Paste the complete robot link, including the complete design code.')
  }
  if (!code.startsWith(prefix)) throw Error('Paste a robot link or a code beginning with PMT1.')
  let result: Design
  try {
    const payload = code.slice(prefix.length)
    if (payload.length > 44000 || !/^[a-zA-Z0-9_-]+$/.test(payload)) throw Error()
    const bytes = Uint8Array.from(atob(payload.replaceAll('-', '+').replaceAll('_', '/')), (c) =>
      c.charCodeAt(0)
    )
    if (bytes.length < 18 || encode(bytes) !== payload) throw Error()
    const footer = new DataView(bytes.buffer, bytes.length - 8)
    const size = footer.getUint32(4, true)
    if (!size || size > maxBytes) throw Error()
    const json = gunzipSync(bytes, { out: new Uint8Array(maxBytes + 1) })
    // fflate's synchronous decoder does not validate the gzip CRC.
    const checksum = gzipSync(json, { level: 0, mtime: 0 }).slice(-8, -4)
    if (json.length !== size || checksum.some((c, i) => c !== footer.getUint8(i))) throw Error()
    result = JSON.parse(strFromU8(json))
  } catch {
    throw Error('This robot code is incomplete or damaged. Copy the entire code and try again.')
  }
  return validate(result, catalog)
}
