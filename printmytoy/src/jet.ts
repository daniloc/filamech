import * as T from 'three'
import { arrays, type Piece } from './assets'
import type { Jet } from './design'

// CAD supplies the displacement of each vertex per mm for the three controls.
// Keep these separate from the cached mesh and leave the lock vertices fixed.
export function jetPreview(piece: Piece) {
  const moves = new Float32Array(Uint8Array.from(atob(piece.jetMoves!), (c) => c.charCodeAt(0)).buffer)
  const { positions, indices } = arrays(piece.mesh)
  const geometry = new T.BufferGeometry()
  const points = new T.BufferAttribute(positions.slice(), 3)
  geometry.setAttribute('position', points)
  geometry.setIndex(new T.BufferAttribute(indices, 1))
  return (from: Jet, to: Jet) => {
    const w = to.width - from.width,
      b = to.bell - from.bell,
      l = to.length - from.length
    for (let i = 0; i < positions.length; i += 3) {
      for (let j = 0; j < 3; j++) {
        const k = 3 * i + j
        points.array[i + j] = positions[i + j] + w * moves[k] + b * moves[k + 3] + l * moves[k + 6]
      }
    }
    points.needsUpdate = true
    geometry.computeVertexNormals()
    geometry.computeBoundingSphere()
    return geometry
  }
}
