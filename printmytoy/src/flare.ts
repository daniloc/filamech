import * as T from 'three'
import { toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js'
import type { ringFrames } from './stack'

type Frame = ReturnType<typeof ringFrames>[number]
// A straight collar may have triangles running from the wrist to the elbow.
// Insert vertices at the ends of the taper before moving the rim. Only this
// temporary preview is deformed. The server cuts the actual bore and ribs.
function splitAt(points: T.Vector3[], y: number) {
  const split: T.Vector3[] = []
  for (let i = 0; i < points.length; i += 3) {
    const tri = points.slice(i, i + 3)
    if (tri.every((p) => p.y >= y - 1e-5) || tri.every((p) => p.y <= y + 1e-5)) {
      split.push(...tri)
      continue
    }
    for (const side of [1, -1]) {
      const clipped: T.Vector3[] = []
      for (let j = 0; j < 3; j++) {
        const a = tri[j],
          b = tri[(j + 1) % 3]
        if ((a.y - y) * side >= 0) clipped.push(a)
        if ((a.y - y) * (b.y - y) < 0) clipped.push(a.clone().lerp(b, (y - a.y) / (b.y - a.y)))
      }
      for (let j = 2; j < clipped.length; j++) split.push(clipped[0], clipped[j - 1], clipped[j])
    }
  }
  return split
}

const cache = new WeakMap<T.BufferGeometry, T.Vector3[]>()
export function previewCollar(source: T.BufferGeometry, from: Frame, to: Frame) {
  const base = from.top - from.length
  let points = cache.get(source)
  if (!points) {
    const attr = source.getAttribute('position')
    points = Array.from({ length: attr.count }, (_, i) => new T.Vector3().fromBufferAttribute(attr, i))
    for (const y of [base + 4.5 - 0.55, base + 10.5 - 0.55]) points = splitAt(points, y)
    cache.set(source, points)
  }
  const coords = new Float32Array(points.length * 3)
  points.forEach(({ x, y, z }, i) => {
    const h = y - base
    const weight = T.MathUtils.clamp((9.95 - h) / 6, 0, 1)
    const scale =
      T.MathUtils.lerp(to.radius, to.rim, weight) / T.MathUtils.lerp(from.radius, from.rim, weight)
    coords[3 * i] = x * scale
    coords[3 * i + 1] =
      y + (from.length - to.length) * T.MathUtils.clamp((from.length - h) / (from.length - 10.5), 0, 1)
    coords[3 * i + 2] = z * scale
  })
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.BufferAttribute(coords, 3))
  return toCreasedNormals(g, 0.44)
}
