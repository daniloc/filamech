import { spawn } from 'node:child_process'
const engine = spawn('./.venv/bin/python', ['-B', '-m', 'printmytoy.geometry.server'], {
  cwd: '..',
  stdio: 'inherit',
})
const web = spawn(process.execPath, ['scripts/preview.mjs'], { stdio: 'inherit' })
let stopping = false
function stop(code) {
  if (stopping) return
  stopping = true
  engine.kill()
  web.kill()
  process.exitCode = code ?? 1
}
for (const p of [engine, web]) {
  p.once('error', () => stop(1))
  p.once('exit', stop)
}
process.on('SIGINT', () => stop(0))
process.on('SIGTERM', () => stop(0))
