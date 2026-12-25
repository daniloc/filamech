// Workers Builds has no Bambu Studio. Reuse the exact, physically approved
// assets, and refuse stale kit inputs or an altered release download.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import {
  globSync,
  readFileSync,
  writeFileSync,
  mkdtempSync,
  mkdirSync,
  renameSync,
  existsSync,
  rmSync,
} from 'node:fs'
import { resolve } from 'node:path'

const manifest = 'cloud-kits.json'
const asset = 'filamech-kits.tar.gz'
const inputs = [
  'armature/**/*.py',
  'prints/**/*.toml',
  'prints/profiles/**/*.json',
  'studies/maintenance/*.py',
  'uv.lock',
  'printmytoy/robots/*.json',
  'printmytoy/geometry/*.py',
  'printmytoy/scripts/*.py',
  'printmytoy/scripts/{colors,illustrate,ink}.mjs',
  'printmytoy/src/{assembly,assets,design,print,shapes}.ts',
]
const hash = createHash('sha256')
// The HTTP transport is deployed with the container and does not participate in baking.
const files = globSync(inputs, { cwd: '..' })
  .filter((file) => file !== 'printmytoy/geometry/server.py')
  .sort()
if (!files.includes('printmytoy/scripts/bake.py') || !files.includes('armature/skeleton.py'))
  throw Error('Run from printmytoy in a full checkout')
for (const file of files)
  hash
    .update(file + '\0')
    .update(readFileSync('../' + file))
    .update('\0')
const source = hash.digest('hex')
const digest = (path) => createHash('sha256').update(readFileSync(path)).digest('hex')
const run = (cmd, ...args) =>
  execFileSync(cmd, args, { stdio: 'inherit', env: { ...process.env, COPYFILE_DISABLE: '1' } })
const tag = process.argv[2]
if (tag) {
  if (!/^kits-[a-z0-9.-]+$/.test(tag)) throw Error('Expected a kits-… release tag')
  run('node', 'scripts/release.mjs', '--production')
  mkdirSync('../out', { recursive: true })
  const output = resolve('../out', asset)
  run('tar', ...(process.platform === 'darwin' ? ['--no-xattrs'] : []), '-czf', output, '-C', 'dist', 'kits')
  writeFileSync(manifest, JSON.stringify({ tag, source, sha256: digest(output) }, null, 2) + '\n')
  console.log(output)
} else {
  const lock = JSON.parse(readFileSync(manifest))
  if (source !== lock.source)
    throw Error('Kit inputs changed. Follow the verified kit release steps in printmytoy/README.md.')
  const tmp = mkdtempSync('.staging-cloud-')
  try {
    const file = tmp + '/' + asset
    run(
      'curl',
      '--proto',
      '=https',
      '--proto-redir',
      '=https',
      '-fsSL',
      '--retry',
      '3',
      '-o',
      file,
      'https://github.com/daniloc/filamech/releases/download/' + lock.tag + '/' + asset
    )
    if (digest(file) !== lock.sha256) throw Error('Kit archive digest mismatch')
    run(
      'tar',
      ...(process.platform === 'linux' ? ['--warning=no-unknown-keyword'] : []),
      // Older pinned archives can contain assets retired by a verified rebuild.
      ...(lock.exclude ?? []).map((path) => '--exclude=' + path),
      '-xzf',
      file,
      '-C',
      tmp
    )
    const kits = 'public/kits'
    if (existsSync(kits)) renameSync(kits, tmp + '/previous')
    try {
      renameSync(tmp + '/kits', kits)
    } catch (e) {
      if (existsSync(tmp + '/previous')) renameSync(tmp + '/previous', kits)
      throw e
    }
    console.log('Verified ' + lock.tag)
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
}
