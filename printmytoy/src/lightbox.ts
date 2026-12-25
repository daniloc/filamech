import * as T from 'three'

// A photographer's light tent for the filament to reflect. Silk and metallic PLA are mostly
// reflection, so the shape of these cards is what makes a print look like a print.
export function lightbox(renderer: T.WebGLRenderer) {
  const scene = new T.Scene()
  const dome = new T.Mesh(
    new T.SphereGeometry(50, 48, 24),
    new T.ShaderMaterial({
      side: T.BackSide,
      vertexShader: `
        varying vec3 way;
        void main() { way = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }`,
      fragmentShader: `
        varying vec3 way;
        void main() {
          float y = normalize(way).y;
          vec3 wall = mix(vec3(.15,.155,.17), vec3(.40,.42,.46), smoothstep(-.05,.9,y));
          gl_FragColor = vec4(mix(vec3(.30,.28,.25), wall, smoothstep(-.35,.05,y)), 1.);
        }`,
    })
  )
  scene.add(dome)
  const card = (x: number, y: number, z: number, w: number, h: number, power: number, tint = 0xffffff) => {
    const m = new T.Mesh(
      new T.PlaneGeometry(w, h),
      new T.MeshBasicMaterial({ color: new T.Color(tint).multiplyScalar(power), side: T.DoubleSide })
    )
    m.position.set(x, y, z)
    m.lookAt(0, 0, 0)
    scene.add(m)
  }
  card(-20, 22, 20, 20, 15, 13, 0xfff6ea) // key, over the left shoulder of the camera
  card(27, 7, 13, 5, 30, 11, 0xeaf1ff) // tall strip that runs down the right side of every limb
  card(-29, 3, 4, 3.5, 28, 7, 0xffffff)
  card(9, 12, -27, 15, 16, 9, 0xdfe9ff) // rim
  card(-17, 9, -25, 9, 20, 6, 0xfff0e0)
  card(0, 32, -2, 18, 12, 6)
  // Black flags beside the key keep an edge on the highlights.
  card(6, 9, 31, 6, 30, 0.03)
  card(-31, 6, 16, 4, 34, 0.03)
  const pmrem = new T.PMREMGenerator(renderer)
  const texture = pmrem.fromScene(scene, 0.012, 0.1, 100).texture
  pmrem.dispose()
  scene.traverse((o) => {
    if (!(o instanceof T.Mesh)) return
    o.geometry.dispose()
    o.material.dispose()
  })
  return texture
}
