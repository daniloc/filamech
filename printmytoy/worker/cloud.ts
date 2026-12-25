import { DurableObject } from 'cloudflare:workers'
import { GeometryCache } from './geometry-cache'
import { CardCache } from './card-cache'
export { default, EditorRoom } from './index'

// A single named instance keeps the checked geometry cache warm across edits.
export class ArmorEngine extends DurableObject<{ CF_VERSION_METADATA: WorkerVersionMetadata }> {
  private geometry?: GeometryCache
  async fetch(request: Request) {
    const body = await request.arrayBuffer()
    if (new URL(request.url).pathname !== '/card') {
      const version = this.env.CF_VERSION_METADATA?.id
      const only = new URL(request.url).pathname === '/checked'
      const run = async () => (only ? new Response(null, { status: 204 }) : this.run(body, false))
      if (!version) return run()
      this.geometry ??= new GeometryCache(this.ctx)
      const response = await this.geometry.serve(version, body, run)
      if (!only && response.status === 200 && !response.headers.has('X-Geometry-Cache')) {
        response.headers.set('X-Geometry-Cache', 'miss')
      }
      return response
    }

    const id = await crypto.subtle.digest('SHA-256', body)
    const cache = new CardCache(this.ctx.storage.sql)
    const hit = cache.get(id)
    if (hit) return this.jpeg(hit.jpeg, hit.expires)

    const response = await this.run(body, true)
    if (!response.ok || response.headers.get('Content-Type') !== 'image/jpeg') return response
    const jpeg = await response.arrayBuffer()
    if (!jpeg.byteLength || jpeg.byteLength > 1000000) return new Response(null, { status: 502 })
    const expires = cache.put(id, jpeg)
    if ((await this.ctx.storage.getAlarm()) === null) await this.ctx.storage.setAlarm(expires)
    return this.jpeg(jpeg, expires)
  }

  async alarm() {
    // An alarm can wake a fresh instance without its original name.
    const geometry = new GeometryCache(this.ctx).prune()
    const card = new CardCache(this.ctx.storage.sql).prune()
    const next = geometry && card ? Math.min(geometry, card) : (geometry ?? card)
    if (next) await this.ctx.storage.setAlarm(next)
  }

  private jpeg(bytes: ArrayBuffer, expires: number) {
    return new Response(bytes, {
      headers: { 'Content-Type': 'image/jpeg', 'X-Card-Expires': String(expires) },
    })
  }

  private async run(body: ArrayBuffer, card: boolean) {
    const engine = this.ctx.container!
    if (!engine.running) {
      engine.start({ image: engine.images.cad, instance: 'standard-1', enableInternet: false })
    }
    await engine.setInactivityTimeout(300_000)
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
        const response = await engine
          .getTcpPort(8080)
          .fetch(card ? 'http://container/card' : 'http://container/armor', {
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
