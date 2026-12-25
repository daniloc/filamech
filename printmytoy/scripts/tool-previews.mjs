// Run from printmytoy/ after changing the preset recipes or CAD.
import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { chromium } from 'playwright-core'
import { examples } from '../src/design.ts'

const parts = JSON.parse(
  execFileSync(
    '.venv/bin/python',
    [
      '-B',
      '-c',
      `
import json, sys
from printmytoy.geometry.tools import build

def mesh(part):
    solid = part.solid.to_mesh()
    return [solid.vert_properties[:, :3].round(4).tolist(), solid.tri_verts.flatten().tolist()]

print(json.dumps({name: [mesh(p) for p in build(tool)] for name, tool in json.load(sys.stdin).items()}))
`,
    ],
    {
      cwd: '..',
      input: JSON.stringify(examples, (key, value) =>
        key === 'color' || key === 'plugColor' ? undefined : value
      ),
      maxBuffer: 32 * 1024 * 1024,
    }
  )
)

const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-unsafe-swiftshader'] })
try {
  mkdirSync('public/tools', { recursive: true })
  const page = await browser.newPage({ viewport: { width: 320, height: 224 } })
  await page.evaluate(() => {
    window.exports = {}
  })
  await page.addScriptTag({ path: createRequire(import.meta.url).resolve('three') })
  for (const [name, tool] of Object.entries(examples)) {
    const colors = tool.rings.map((r) => r.color ?? '#efa22f')
    if (name !== 'wrench') colors.push(tool.plugColor ?? '#32e4ee')
    colors.push(tool.color ?? '#176877')
    await page.evaluate(
      ({ meshes, colors }) => {
        const T = window.exports
        const scene = new T.Scene()
        const group = new T.Group()
        scene.add(group)
        meshes.forEach(([points, indices], i) => {
          const g = new T.BufferGeometry()
          g.setAttribute('position', new T.Float32BufferAttribute(points.flat(), 3))
          g.setIndex(indices)
          const material = new T.MeshStandardMaterial({
            color: colors[i],
            roughness: 0.53,
            metalness: 0.24,
            flatShading: true,
          })
          group.add(new T.Mesh(g, material))
        })
        group.rotation.set(-0.55, 0.18, 1.23, 'ZXY')
        const box = new T.Box3().setFromObject(group, true)
        group.position.sub(box.getCenter(new T.Vector3()))
        const { x, y } = box.getSize(new T.Vector3())
        const h = Math.max(x * 0.7, y) * 0.54
        const camera = new T.OrthographicCamera(-h / 0.7, h / 0.7, h, -h, 1, 500)
        camera.position.z = 200
        scene.add(new T.HemisphereLight(0xfffaff, 0xb0b3ca, 1.8))
        for (const [x, y, z, power] of [
          [4, 7, 3, 2.6],
          [-2, 1, -2, 3],
          [1, -3, 1, 0.6],
        ]) {
          const light = new T.DirectionalLight(0xffffff, power)
          light.position.set(x, y, z)
          scene.add(light)
        }
        const renderer = new T.WebGLRenderer({ alpha: true, antialias: true })
        renderer.setSize(320, 224)
        document.body.style.margin = '0'
        document.body.replaceChildren(renderer.domElement)
        renderer.render(scene, camera)
      },
      { meshes: parts[name], colors }
    )
    await page.screenshot({ path: 'public/tools/' + name + '.png', omitBackground: true })
  }
} finally {
  await browser.close()
}
