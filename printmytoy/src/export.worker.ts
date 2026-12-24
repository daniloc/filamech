import { pack } from './print.ts'
self.onmessage = async ({ data }) => {
  try {
    const out = await pack(data.parts, data.format, data.base, data.design)
    self.postMessage({ out }, { transfer: [out.buffer] })
  } catch (e) {
    self.postMessage({ error: String(e) })
  }
}
