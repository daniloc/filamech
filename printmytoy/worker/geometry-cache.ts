// Only the named workshop owns this table. The first visitor still gets the
// live stream, even if the response is too large to keep or storage fails.
const lifetime = 24 * 60 * 60 * 1000
// Leave room for the key and record overhead under SQLite's 8 MB row limit.
// Two custom tool arms with a full suit can exceed 6 MB.
const limit = 7_500_000

function complete(bytes: Uint8Array) {
  const text = new TextDecoder('utf-8', { fatal: true }).decode(bytes)
  if (!text.endsWith('\n')) return false
  const lines = text.slice(0, -1).split('\n')
  const { prints, checks, error } = JSON.parse(lines.pop()!)
  if (error || !prints || !lines.length || Object.keys(prints).length !== lines.length) return false
  for (const side of ['L', 'R']) {
    const check = checks?.[side]
    if (!Number.isFinite(check?.gap) || check.gap < 0 || !Number.isInteger(check.poses) || check.poses <= 0)
      return false
  }
  const expected = new Set(Object.keys(prints))
  for (const line of lines) {
    const row = JSON.parse(line)
    if (
      row.error ||
      !expected.delete(row.preview) ||
      !Array.isArray(row.pieces) ||
      !row.pieces.length ||
      !Array.isArray(prints[row.preview]) ||
      row.pieces.length !== prints[row.preview].length
    )
      return false
  }
  return true
}

async function collect(stream: ReadableStream<Uint8Array>) {
  const reader = stream.getReader()
  const chunks: Uint8Array[] = []
  let size = 0
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    size += value.length
    if (size > limit) {
      // Cancelling one branch of a tee can wait for the live reader.
      void reader.cancel().catch(() => {})
      return
    }
    chunks.push(value)
  }
  const data = new Uint8Array(size)
  let index = 0
  for (const chunk of chunks) {
    data.set(chunk, index)
    index += chunk.length
  }
  if (complete(data)) return data.buffer
}

export class GeometryCache {
  private pending = new Map<string, Promise<void>>()
  private sql: SqlStorage
  private initialized = false
  private ctx: DurableObjectState
  constructor(ctx: DurableObjectState) {
    this.ctx = ctx
    this.sql = ctx.storage.sql
  }

  private initialize() {
    if (this.initialized) return
    this.sql.exec(
      'CREATE TABLE IF NOT EXISTS geometry (id TEXT PRIMARY KEY, expires INTEGER NOT NULL, result BLOB NOT NULL)'
    )
    this.initialized = true
  }

  async serve(version: string, body: ArrayBuffer, run: () => Promise<Response>) {
    // The browser removes paint and other non-geometric choices before POST.
    // Keep the exact CAD input identity, never trust a caller-provided key.
    const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', body))
    const id = version + ':' + btoa(String.fromCharCode(...hash))
    while (this.pending.has(id)) await this.pending.get(id)
    let hit
    try {
      this.initialize()
      hit = this.sql
        .exec<{ result: ArrayBuffer }>('SELECT result FROM geometry WHERE id=? AND expires>?', id, Date.now())
        .toArray()[0]
    } catch {
      // Storage outages should only cost an extra build.
      return run()
    }
    if (hit)
      return new Response(hit.result, {
        headers: {
          'Content-Type': 'application/x-ndjson',
          'Cache-Control': 'no-store, no-transform',
          'X-Geometry-Cache': 'hit',
        },
      })

    // Never pass a live response between visitors. Followers read the
    // completed bytes from SQLite, or retry normally if the build failed.
    const first = run()
    const saving = first
      .then((response) => {
        if (
          response.status === 200 &&
          response.body &&
          response.headers.get('Content-Type')?.startsWith('application/x-ndjson')
        ) {
          return this.store(id, response.clone().body!)
        }
      })
      .catch(() => {
        console.warn('Could not cache CAD response')
      })
      .finally(() => this.pending.delete(id))
    this.pending.set(id, saving)
    this.ctx.waitUntil(saving)
    return first
  }

  private async store(id: string, stream: ReadableStream<Uint8Array>) {
    const bytes = await collect(stream)
    if (!bytes) return
    const expires = Date.now() + lifetime
    if ((await this.ctx.storage.getAlarm()) === null) await this.ctx.storage.setAlarm(expires)
    this.sql.exec('INSERT OR REPLACE INTO geometry VALUES (?, ?, ?)', id, expires, bytes)
    this.sql.exec(
      'DELETE FROM geometry WHERE rowid IN (SELECT rowid FROM geometry ORDER BY expires DESC, rowid DESC LIMIT -1 OFFSET 64)'
    )
  }

  prune(now = Date.now()) {
    this.initialize()
    this.sql.exec('DELETE FROM geometry WHERE expires<=?', now)
    return this.sql
      .exec<{ expires: number }>('SELECT expires FROM geometry ORDER BY expires LIMIT 1')
      .toArray()[0]?.expires
  }
}
