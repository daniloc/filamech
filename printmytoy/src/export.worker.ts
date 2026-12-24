import { pack, kitArchive } from './print.ts'
self.onmessage = async ({ data }) => {
  try {
    const archive = data.parts.length > 1
    const out = archive
      ? await kitArchive(data.parts, data.format, data.design, { labels: data.labels })
      : await pack(data.parts, data.format, data.base, data.design)
    self.postMessage({ out, archive }, { transfer: [out.buffer] })
  } catch (e) {
    self.postMessage({ error: String(e) })
  }
}
