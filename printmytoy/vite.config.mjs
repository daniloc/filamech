import { createHash } from 'node:crypto'
import { globSync, readFileSync } from 'node:fs'

// Persisted fit proofs must expire when the CAD engine or the base kit changes,
// including builds where the client-side code itself did not change.
const digest = createHash('sha256')
for (const file of globSync([
  '../armature/**/*.py',
  'geometry/**/*.py',
  'scripts/checks.py',
  'robots/*.json',
  'public/kits/catalog.json',
  'Dockerfile',
]).sort()) {
  digest.update(file).update(readFileSync(file))
}
export default {
  build: { rollupOptions: { input: ['index.html', 'scripts/cards.html'] } },
  define: { 'import.meta.env.VITE_CAD_VERSION': JSON.stringify(digest.digest('hex')) },
}
