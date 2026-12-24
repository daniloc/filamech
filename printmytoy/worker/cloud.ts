import { DurableObject } from 'cloudflare:workers'
export { default, EditorRoom } from './index'

// A single named instance keeps the checked geometry cache warm across edits.
export class ArmorEngine extends DurableObject {
  async fetch(request: Request) {
    const engine = this.ctx.container!
    if (!engine.running) {
      engine.start({ image: engine.images.cad, instance: 'standard-1', enableInternet: false })
    }
    await engine.setInactivityTimeout(300_000)
    const body = await request.arrayBuffer()
    // Wait for Python and the geometry libraries before sending the body once.
    for (let attempt = 0; attempt < 80; attempt++) {
      let ready = false
      try {
        const res = await engine.getTcpPort(8080).fetch('http://container/ready', {
          method: 'HEAD',
          signal: AbortSignal.timeout(600),
        })
        ready = res.ok
      } catch {
        // A cold container can refuse connections until Python starts listening.
      }
      if (ready) {
        const response = await engine.getTcpPort(8080).fetch('http://container/armor', {
          method: 'POST',
          body,
          headers: { 'Content-Type': 'application/json' },
        })
        return new Response(response.body, { status: response.status, headers: response.headers })
      }
      if (!engine.running) break
      await scheduler.wait(200)
    }
    return new Response('Geometry engine is starting. Retry shortly.', { status: 503 })
  }
}
