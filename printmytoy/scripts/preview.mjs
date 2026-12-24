// Watcher reloads discard all in-memory MCP rooms. Keep the preview on one build.
import { unstable_startWorker } from 'wrangler'
const worker = await unstable_startWorker({
  config: 'wrangler.jsonc',
  dev: {
    watch: false,
    server: { hostname: '127.0.0.1', port: Number(process.env.PMT_PORT ?? 8797) },
    inspector: { port: 0 },
    logLevel: 'warn',
  },
})
worker.raw.on('error', (e) => {
  console.error(e.reason ?? e.message)
  process.exit(1)
})
console.log('Print My Toy preview', (await worker.url).origin)
async function stop() {
  await worker.dispose()
  process.exit(0)
}
process.once('SIGINT', stop)
process.once('SIGTERM', stop)
