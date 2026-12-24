// Orthographic hidden-line drawings for the assembly manual. Keep depth and
// face normals so contours can be heavier than folds, without triangle edges.
import { crc32, deflateSync } from 'node:zlib'
import { Box3, Matrix4, Vector3 } from 'three'

function word(n) {
  const b = Buffer.alloc(4)
  b.writeUInt32BE(n)
  return b
}
function chunk(name, data) {
  const body = Buffer.concat([Buffer.from(name), data])
  return Buffer.concat([word(data.length), body, word(crc32(body))])
}
// 8-bit monochrome PNG. White pixels are transparent over the drafting paper.
function png(w, h, pixels) {
  const header = Buffer.concat([word(w), word(h), Buffer.from([8, 0, 0, 0, 0])])
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk('IHDR', header),
    chunk('tRNS', Buffer.from([0, 255])),
    chunk('IDAT', deflateSync(pixels)),
    chunk('IEND', Buffer.alloc(0)),
  ]).toString('base64')
}

function raster(w, h, parts, weight, behind) {
  const size = w * h
  const depth = new Float32Array(size).fill(-Infinity)
  const nx = new Float32Array(size),
    ny = new Float32Array(size),
    nz = new Float32Array(size)
  const A = new Vector3(),
    B = new Vector3(),
    C = new Vector3(),
    normal = new Vector3()
  for (const { points, indices } of parts) {
    for (let i = 0; i < (indices?.length ?? points.length / 3); i += 3) {
      A.fromArray(points, 3 * (indices?.[i] ?? i))
      B.fromArray(points, 3 * (indices?.[i + 1] ?? i + 1))
      C.fromArray(points, 3 * (indices?.[i + 2] ?? i + 2))
      const left = Math.max(0, Math.ceil(Math.min(A.x, B.x, C.x)))
      const right = Math.min(w - 1, Math.floor(Math.max(A.x, B.x, C.x)))
      const top = Math.max(0, Math.ceil(Math.min(A.y, B.y, C.y)))
      const bottom = Math.min(h - 1, Math.floor(Math.max(A.y, B.y, C.y)))
      B.sub(A)
      C.sub(A)
      normal.crossVectors(B, C)
      if (Math.abs(normal.z) < 1e-7) continue
      const inv = 1 / normal.z
      normal.normalize().multiplyScalar(Math.sign(inv))
      for (let y = top; y <= bottom; y++) {
        for (let x = left; x <= right; x++) {
          const u = ((x - A.x) * C.y - (y - A.y) * C.x) * inv
          const v = ((y - A.y) * B.x - (x - A.x) * B.y) * inv
          if (u < 0 || v < 0 || u + v > 1) continue
          const z = A.z + B.z * u + C.z * v,
            p = y * w + x
          if (z <= depth[p]) continue
          depth[p] = z
          nx[p] = normal.x
          ny[p] = normal.y
          nz[p] = normal.z
        }
      }
    }
  }
  const pixels = Buffer.alloc((w + 1) * h, 255)
  const ink = new Uint8Array(size)
  for (let y = 0; y < h; y++) {
    pixels[y * (w + 1)] = 0
    for (let x = 0; x < w; x++) {
      const p = y * w + x
      if (depth[p] === -Infinity || (behind && depth[p] < behind[p])) continue
      const light = 0.47 * nz[p] - 0.33 * nx[p] - 0.74 * ny[p]
      const tone = light > 0.5 ? 254 : light > 0.15 ? 241 : light > -0.18 ? 218 : 192
      pixels[p + y + 1] = behind ? tone - 78 : tone
      let line = 0
      for (const d of [-w, w, 1, -1]) {
        const q = p + d
        if (depth[q] === -Infinity) {
          line = 3
          break
        }
        if (depth[p] - depth[q] > 4) line = 2
        else if (!line && nx[p] * nx[q] + ny[p] * ny[q] + nz[p] * nz[q] < 0.86) line = 1
      }
      if (!line) continue
      const radius = weight * (line === 3 ? 2.4 : line === 2 ? 1.7 : 1.05)
      const r = Math.floor(radius)
      for (let j = -r; j <= r; j++)
        for (let i = -r; i <= r; i++) {
          if (i * i + j * j <= radius * radius) ink[p + j * w + i] = 1
        }
    }
  }
  for (let p = 0; p < size; p++) if (ink[p]) pixels[p + 1 + Math.floor(p / w)] = 27
  return { data: png(w, h, pixels), depth }
}

// Fit the supplied assembly into a drawing rectangle. Return the same
// projection for dimension lines, leaders and insertion arrows.
export function view(parts, rect, eye, up = [0, 1, 0], weight = 1) {
  const camera = new Matrix4().lookAt(new Vector3(...eye), new Vector3(), new Vector3(...up)).transpose()
  const bounds = new Box3(),
    point = new Vector3()
  const meshes = parts.map(([mesh, transform = new Matrix4()]) => {
    const m = camera.clone().multiply(transform)
    const points = new Float32Array(mesh.positions.length)
    for (let i = 0; i < points.length; i += 3) {
      point.fromArray(mesh.positions, i).applyMatrix4(m).toArray(points, i)
      bounds.expandByPoint(point)
    }
    return { points, indices: mesh.indices }
  })
  const [x, y, width, height] = rect
  const w = width * 3,
    h = height * 3
  const center = bounds.getCenter(point)
  const size = bounds.getSize(new Vector3())
  const scale = Math.min((w - 18) / size.x, (h - 18) / size.y)
  const fit = new Matrix4()
    .makeScale(scale, -scale, scale)
    .setPosition(w / 2 - center.x * scale, h / 2 + center.y * scale, 0)
  for (const { points } of meshes)
    for (let i = 0; i < points.length; i += 3) point.fromArray(points, i).applyMatrix4(fit).toArray(points, i)
  const { data, depth } = raster(w, h, meshes, weight)
  return {
    image: `<image x="${x}" y="${y}" width="${width}" height="${height}" href="data:image/png;base64,${data}"/>`,
    // Project the moving web into a small crop. Test against the shell so
    // the web disappears behind the peg when the operator rocks it back.
    overlay(mesh) {
      const m = fit.clone().multiply(camera)
      const points = new Float32Array(mesh.positions.length)
      const box = new Box3()
      for (let i = 0; i < points.length; i += 3) {
        point.fromArray(mesh.positions, i).applyMatrix4(m).toArray(points, i)
        box.expandByPoint(point)
      }
      const dx = Math.floor(box.min.x / 3) * 3 - 6,
        dy = Math.floor(box.min.y / 3) * 3 - 6
      const width = Math.ceil((box.max.x - dx) / 3) + 2,
        height = Math.ceil((box.max.y - dy) / 3) + 2
      const left = x + dx / 3,
        top = y + dy / 3
      const crop = new Float32Array(9 * width * height).fill(-Infinity)
      for (let row = 0; row < height * 3; row++) {
        if (row + dy < 0 || row + dy >= h) continue
        const from = (row + dy) * w
        crop.set(
          depth.subarray(from + Math.max(0, dx), from + Math.min(w, dx + width * 3)),
          row * width * 3 + Math.max(0, -dx)
        )
      }
      for (let i = 0; i < points.length; i += 3) {
        points[i] -= dx
        points[i + 1] -= dy
      }
      const layer = raster(width * 3, height * 3, [{ points, indices: mesh.indices }], weight, crop)
      return `<image x="${left}" y="${top}" width="${width}" height="${height}" href="data:image/png;base64,${layer.data}"/>`
    },
    at(...coords) {
      const p = new Vector3(...coords).applyMatrix4(camera).applyMatrix4(fit)
      return [x + p.x / 3, y + p.y / 3]
    },
  }
}
