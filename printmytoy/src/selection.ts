import * as T from 'three'
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js'

// Render a depth-tested selection mask after the studio pass. The contour stays
// the same width in screen pixels at every zoom and never tints the filament.
export function selectionPass(renderer: T.WebGLRenderer) {
  const target = new T.WebGLRenderTarget(1, 1)
  const ink = new T.MeshBasicMaterial({ color: 0xffffff })
  const blocker = new T.MeshBasicMaterial({ color: 0 })
  const size = new T.Vector2()
  const quad = new FullScreenQuad(
    new T.ShaderMaterial({
      uniforms: { mask: { value: target.texture }, pixel: { value: size } },
      transparent: true,
      depthTest: false,
      depthWrite: false,
      vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position.xy, 0., 1.);
      }`,
      fragmentShader: `
      uniform sampler2D mask;
      uniform vec2 pixel;
      varying vec2 vUv;
      void main() {
        float center = texture2D(mask, vUv).r;
        float inner = 0., nearEdge = 0., farEdge = 0.;
        for (int i = 0; i < 8; i++) {
          float t = float(i) * 0.78539816;
          vec2 d = pixel * vec2(cos(t), sin(t));
          inner = max(inner, texture2D(mask, vUv + d * 1.0).r);
          nearEdge = max(nearEdge, texture2D(mask, vUv + d * 3.0).r);
          farEdge = max(farEdge, texture2D(mask, vUv + d * 4.0).r);
        }
        gl_FragColor = vec4(mix(vec3(.09,.08,.07), vec3(1.,.64,.39), nearEdge * (1. - inner)),
                            (1.-center) * max(nearEdge, farEdge*.8));
      }`,
    })
  )
  return (root: T.Group, camera: T.Camera, selected: Set<T.Mesh>) => {
    if (!selected.size) return
    renderer.getSize(size)
    target.setSize(
      Math.round(size.x * renderer.getPixelRatio()),
      Math.round(size.y * renderer.getPixelRatio())
    )
    size.set(1 / size.x, 1 / size.y)
    const saved = new Map<T.Mesh, T.Material | T.Material[]>()
    const shadows = renderer.shadowMap.autoUpdate
    try {
      root.traverseVisible((mesh) => {
        if (!(mesh instanceof T.Mesh)) return
        saved.set(mesh, mesh.material)
        mesh.material = selected.has(mesh) ? ink : blocker
      })
      renderer.shadowMap.autoUpdate = false
      renderer.setRenderTarget(target)
      renderer.render(root, camera)
      renderer.setRenderTarget(null)
      renderer.autoClear = false
      quad.render(renderer)
    } finally {
      renderer.setRenderTarget(null)
      renderer.autoClear = true
      renderer.shadowMap.autoUpdate = shadows
      for (const [mesh, material] of saved) mesh.material = material
    }
  }
}
