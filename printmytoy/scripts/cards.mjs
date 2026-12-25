// Render real, locally baked meshes and the same illustrations used by the build guide.
import { chromium } from 'playwright-core'
import { createServer } from 'vite'
import { mkdirSync } from 'node:fs'
import { kits, card } from '../src/cards.ts'

const server = await createServer({ server: { host: '127.0.0.1', port: 0, open: false, hmr: false } })
await server.listen()
const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-unsafe-swiftshader'] })
try {
  mkdirSync('public/cards', { recursive: true })
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 2 })
  page.on('pageerror', (err) => console.error(err.message))
  const targets = [
    ['lineup'],
    ...kits.flatMap((kit) => ['home', 'edit', 'guide'].map((mode) => [mode, kit.toLowerCase()])),
  ]
  for (const [mode, id] of targets) {
    const key = card(id ? mode : 'home', id).key
    if (process.argv.length > 2 && !process.argv.includes(key)) continue
    const url = new URL('/scripts/cards.html', server.resolvedUrls.local[0])
    url.searchParams.set('page', mode)
    if (id) url.searchParams.set('id', id)
    await page.goto(url.href)
    await page.waitForSelector('body[data-ready]', { timeout: 20000 })
    await page.screenshot({ path: 'public/cards/' + key + '.jpg', scale: 'css', quality: 94 })
    console.log(key)
  }
} finally {
  await browser.close()
  await server.close()
}
