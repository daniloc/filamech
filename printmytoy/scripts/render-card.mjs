// Run only in the local preview or the offline CAD container. The browser can
// load the bundled card, the baked kit assets and the local CAD endpoint only.
import { chromium } from 'playwright-core'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
const dist = fileURLToPath(new URL('../dist/', import.meta.url))
const design = JSON.parse(readFileSync(0, 'utf8'))
const origin = 'https://renderer.invalid'
const browser = await chromium.launch({
  channel: process.platform === 'darwin' ? 'chrome' : undefined,
  args: ['--enable-unsafe-swiftshader', '--disable-dev-shm-usage'],
  timeout: 10000,
})
try {
  const page = await browser.newPage({
    viewport: { width: 1200, height: 630 },
    deviceScaleFactor: 1,
    serviceWorkers: 'block',
  })
  page.on('pageerror', (e) => console.error(e.message))
  await page.route('**/*', async (route) => {
    const req = route.request()
    const { origin: host, pathname } = new URL(req.url())
    if (host !== origin) return route.abort()
    if (pathname === '/design.json') return route.fulfill({ json: design })
    if (pathname === '/visual' && req.method() === 'POST') {
      const response = await fetch('http://127.0.0.1:' + (process.env.CAD_PORT || 8798) + '/visual', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: req.postData(),
        signal: AbortSignal.timeout(42000),
      })
      return route.fulfill({
        status: response.status,
        contentType: 'application/x-ndjson',
        body: Buffer.from(await response.arrayBuffer()),
      })
    }
    if (
      !/^\/(scripts\/cards\.html|assets\/[\w.-]+|kits\/[\w./-]+|(?:paper|bot|filamech)\.svg)$/.test(pathname)
    )
      return route.abort()
    return route.fulfill({ path: dist + pathname.slice(1) })
  })
  await page.goto(origin + '/scripts/cards.html?page=edit&custom=1&id=' + encodeURIComponent(design.base))
  await page.waitForSelector('body[data-ready]', { timeout: 66000 })
  const bytes = await page.screenshot({ type: 'jpeg', scale: 'css', quality: 92 })
  process.stdout.write(bytes)
} finally {
  await browser.close()
}
