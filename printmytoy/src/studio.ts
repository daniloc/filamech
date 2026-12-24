import { morph, outlineOf } from './morph'
import type { Shape } from './shapes'
import type { Site } from './design'
import * as T from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { toCreasedNormals, mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { arrays, load, type MeshData, type Piece } from './assets.ts'
import { defaultJet, jetIndex, toolKeys, type Design, type Tool } from './design.ts'
import { ringHandles } from './handles'
import { jetPreview } from './jet'
import { previewCollar } from './flare'
import { selectionPass } from './selection'
import { ringFrames } from './stack'

const rad = Math.PI / 180
const xyz = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z)
const clamp = T.MathUtils.clamp
function group(parent: T.Object3D, x = 0, y = 0, z = 0) {
  const g = new T.Group()
  parent.add(g)
  g.position.set(x, y, z)
  return g
}
const geoCache = new WeakMap<MeshData, T.BufferGeometry>()
function shape(raw: MeshData) {
  let g = geoCache.get(raw)
  if (!g) {
    const { positions, indices } = arrays(raw)
    const b = new T.BufferGeometry()
    b.setAttribute('position', new T.BufferAttribute(positions, 3))
    b.setIndex(new T.BufferAttribute(indices, 1))
    const cuts = raw[2]
    if (cuts?.length) {
      // A designed crease is one edge all the way across a curved panel.
      // Averaging by face angle alone breaks that edge into shiny patches.
      const groups: number[][] = Array.from({ length: cuts.length + 1 }, () => [])
      for (let i = 0; i < indices.length; i += 3) {
        const a = indices[i],
          c = indices[i + 1],
          d = indices[i + 2]
        const height = (positions[a * 3 + 1] + positions[c * 3 + 1] + positions[d * 3 + 1]) / 3
        const band = cuts.filter((cut) => height > cut).length
        groups[band].push(a, c, d)
      }
      g = mergeGeometries(
        groups
          .filter((group) => group.length)
          .map((group) => {
            b.setIndex(group)
            return toCreasedNormals(b, 0.75)
          })
      )
    } else g = toCreasedNormals(b, cuts ? 0.75 : 0.44)
    geoCache.set(raw, g)
  }
  return g
}
export async function studio(
  host: HTMLElement,
  pick: (slot: string, index?: number, piece?: string) => void,
  finish: (slot: string, tool: Tool) => void
) {
  const frame = await load<Record<string, MeshData>>('frame.bin')
  const scene = new T.Scene(),
    camera = new T.OrthographicCamera(-100, 100, 110, -110, 0.1, 1600)
  const renderer = new T.WebGLRenderer({
    antialias: true,
    alpha: true,
    powerPreference: 'low-power',
    preserveDrawingBuffer: true,
  })
  const canvas = renderer.domElement
  host.insertBefore(canvas, host.firstChild)
  canvas.setAttribute('aria-label', '3D robot. Drag a limb to pose or drag the background to rotate.')
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  scene.add(new T.HemisphereLight(0xf4f8ff, 0xc1bec0, 1.06))
  function light(color: number, i: number, x: number, y: number, z: number) {
    const l = new T.DirectionalLight(color, i)
    l.position.set(x, y, z)
    scene.add(l)
    return l
  }
  const sun = light(0xfffaf5, 2.48, -170, 292, 170)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  Object.assign(sun.shadow.camera, { left: -150, right: 150, top: 150, bottom: -150, near: 50, far: 590 })
  sun.shadow.normalBias = 0.11
  sun.shadow.bias = -0.00009
  light(0xc3d4ff, 2.05, 110, 105, -90)
  light(0xffe7d2, 0.39, 20, -60, 90)
  const floor = new T.Mesh(
    new T.PlaneGeometry(650, 650),
    new T.ShadowMaterial({ color: 0x32261c, opacity: 0.23 })
  )
  // Feather the long, low-angle cast shadow into the paper. Contact
  // shadows follow the feet as they move and fade for a lifted boot.
  const feet = [xyz(), xyz()]
  floor.material.onBeforeCompile = (shader) => {
    shader.uniforms.uFeet = { value: feet }
    shader.vertexShader =
      'varying vec2 sheetPoint;\n' +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\n sheetPoint = vec2(position.x,-position.y);'
      )
    shader.fragmentShader =
      `
      varying vec2 sheetPoint;
      uniform vec3 uFeet[2];
      float contact(vec3 foot) {
        vec2 d = (sheetPoint-foot.xz)/vec2(16.,23.);
        return exp(-dot(d,d))*(1.-smoothstep(-87.,-66.,foot.y));
      }
    ` +
      shader.fragmentShader.replace(
        '#include <tonemapping_fragment>',
        `
      gl_FragColor.a *= 1.-smoothstep(38.,106.,length(sheetPoint));
      gl_FragColor.a += 0.52*max(contact(uFeet[0]),contact(uFeet[1]));
      #include <tonemapping_fragment>
    `
      )
  }
  floor.rotation.x = -Math.PI / 2
  floor.position.y = -107
  floor.receiveShadow = true
  scene.add(floor)
  const root = group(scene),
    mounts: Record<string, T.Group> = {},
    joints: Record<string, T.Group> = {}
  // Shared softbox reflections give both matte and silk surfaces a highlight.
  let reflection: T.Texture | undefined
  function softboxes() {
    if (!reflection) {
      const pmrem = new T.PMREMGenerator(renderer),
        room = new RoomEnvironment()
      reflection = pmrem.fromScene(room, 0.025).texture
      pmrem.dispose()
      room.dispose()
    }
    return reflection
  }
  function surface(
    m: T.MeshStandardMaterial,
    color: string,
    finish: 'frame' | 'visor' | 'shell',
    prism: boolean
  ) {
    const shift = prism && color.toLowerCase() === '#10335a' && finish === 'shell'
    const glossy = prism && (shift || finish !== 'shell')
    m.color.set(color)
    m.metalness = glossy
      ? shift
        ? 0.48
        : 0.71
      : finish === 'frame'
        ? 0.16
        : finish === 'visor'
          ? 0.25
          : 0.05
    m.roughness = glossy
      ? shift
        ? 0.29
        : 0.23
      : finish === 'frame'
        ? 0.49
        : finish === 'visor'
          ? 0.28
          : 0.46
    m.envMap = softboxes()
    m.envMapIntensity = shift ? 0.2 : glossy ? 0.88 : 0.29
    const signature = shift ? 'silk' : glossy ? 'metal' : 'matte'
    if (m.userData.finish === signature) return
    m.userData.finish = signature
    m.customProgramCacheKey = () => signature
    m.onBeforeCompile = (shader) => {
      if (!shift) return
      // View-space facets pick up opposing sides of a dual-extrusion silk strand.
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <normal_fragment_maps>',
        `
        #include <normal_fragment_maps>
        float facing = clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0);
        float flip = smoothstep(-0.45,0.58,normal.x + 0.36*normal.y + 0.33*(1.0-facing));
        vec3 cobalt = vec3(0.002,0.012,0.081);
        vec3 lagoon = vec3(0.001,0.092,0.085);
        diffuseColor.rgb = mix(cobalt,lagoon,flip);
        diffuseColor.rgb += vec3(0.003,0.024,0.034)*pow(1.0-facing,2.0);
      `
      )
    }
    m.needsUpdate = true
  }
  const metal = new T.MeshStandardMaterial()
  function put(raw: MeshData, parent: T.Group, mat: T.MeshStandardMaterial, slot: string) {
    const mesh = new T.Mesh(shape(raw), mat)
    mesh.castShadow = mesh.receiveShadow = true
    mesh.userData.slot = slot
    parent.add(mesh)
    return mesh
  }
  function pin(name: string, parent: T.Group, x = 0, y = 0, z = 0) {
    const joint = group(parent, x, y, z)
    joints[name] = joint
    mounts[name] = group(joint)
    return joint
  }
  put(frame.pelvis, root, metal, 'pelvis')
  mounts.pelvis = group(root)
  const torso = pin('chest', root, 0, 11, -4.4)
  put(frame.chest, torso, metal, 'chest')
  put(frame.reactor, torso, metal, 'chest')
  mounts.chest_back = mounts.chest
  const head = pin('head', torso, 0, 52)
  for (const s of ['L', 'R']) {
    const sign = s === 'L' ? 1 : -1,
      armHalf = group(torso),
      legHalf = group(root)
    armHalf.scale.x = legHalf.scale.x = sign
    const arm = pin('upper_arm' + s, armHalf, 26, 33),
      fore = pin('forearm' + s, arm, 0, -36)
    put(frame.upper_arm, arm, metal, 'upper_arm' + s).rotation.y = Math.PI / 2
    mounts['upper_arm' + s].rotation.y = Math.PI / 2
    put(frame.forearm, fore, metal, 'forearm' + s)
    const wrist = group(fore, 0, -35.5)
    wrist.rotation.y = Math.PI / 2
    mounts['hand' + s] = wrist
    wrist.scale.x = -1
    const thigh = pin('thigh' + s, legHalf, 15),
      shin = pin('shin' + s, thigh, 0, -44)
    put(frame.thigh, thigh, metal, 'thigh' + s).rotation.y = Math.PI / 2
    put(frame.shin, shin, metal, 'shin' + s)
    pin('foot' + s, shin, 0, -44)
    mounts['foot' + s].rotation.y = -Math.PI / 2
    mounts['foot' + s].scale.z = -1
  }
  let yaw = -0.42,
    pitch = 0.112,
    zoom = 1,
    exploded = false,
    poseMode = true,
    bare = false,
    focus = '',
    stage = 0
  const highlight = selectionPass(renderer)
  let selected: string[] = []
  let selectedRing: number | undefined
  let selectedDetail = ''
  let capturing = false
  const worn = new Map<string, T.Mesh<T.BufferGeometry, T.MeshStandardMaterial>>()
  let current: Design | undefined
  let jetSlot = ''
  const transient = new Map<T.Mesh, { original: T.BufferGeometry; morph?: ReturnType<typeof jetPreview> }>()
  function restorePreview() {
    for (const [mesh, { original }] of transient) {
      mesh.geometry.dispose()
      mesh.geometry = original
    }
    transient.clear()
  }
  const handles = ringHandles(
    host,
    pick,
    (slot, tool) => {
      const base = current?.slots[slot]?.tool
      if (base && tool?.jet && tool.jet !== base.jet) {
        const side = slot.endsWith('L') ? 'left' : 'right'
        for (const name of ['cap_' + tool.cap + '_', 'bell_plug_']) {
          const mesh = worn.get(name + side)
          if (!mesh?.userData.piece?.jetMoves) continue
          const morph = transient.get(mesh)?.morph ?? jetPreview(mesh.userData.piece)
          if (!transient.has(mesh)) transient.set(mesh, { original: mesh.geometry, morph })
          mesh.geometry = morph(base.jet ?? defaultJet, tool.jet)
        }
        draw()
        return
      }
      layout()
      if (tool && current) {
        // Only transform the displayed meshes. The CAD cache stays untouched.
        const before = ringFrames(current.slots[slot].tool!.rings)
        const keys = toolKeys(tool, slot)
        ringFrames(tool.rings).forEach((frame, i) => {
          const mesh = worn.get(keys[i])!
          if (
            !i &&
            (frame.radius !== before[i].radius ||
              frame.rim !== before[i].rim ||
              (frame.rim !== frame.radius && frame.length !== before[i].length))
          ) {
            transient.set(mesh, { original: mesh.geometry })
            mesh.geometry = previewCollar(mesh.geometry, before[i], frame)
            return
          }
          const radial = frame.radius / before[i].radius
          mesh.scale.set(radial, frame.length / before[i].length, radial)
          mesh.position.y = frame.top - before[i].top * mesh.scale.y
        })
      }
      draw()
    },
    finish,
    revealBone
  )
  // Fade only the sleeves on the constrained arm. The shared skeleton
  // material, CAD meshes and wrist cap always stay intact.
  let reveal: { slot: string; started: number } | undefined
  let animation = 0
  function revealBone(slot: string) {
    reveal = { slot, started: performance.now() }
    if (!animation) animation = requestAnimationFrame(animateReveal)
  }
  function animateReveal() {
    animation = 0
    render()
    if (reveal) animation = requestAnimationFrame(animateReveal)
  }
  function render() {
    const elapsed = reveal ? performance.now() - reveal.started : 0
    if (elapsed >= 1150) reveal = undefined
    const fade = reveal ? Math.min(1, elapsed / 100, (1150 - elapsed) / 400) : 0
    for (const mesh of worn.values()) {
      if (mesh.userData.ring === undefined || mesh.userData.cap) continue
      const fading = !!reveal && mesh.userData.slot === reveal.slot
      const mat = mesh.material
      if (mat.transparent !== fading) {
        mat.transparent = fading
        mat.depthWrite = mesh.castShadow = !fading
        mat.needsUpdate = true
      }
      mat.opacity = fading ? 1 - 0.91 * fade : 1
    }
    joints.footL.getWorldPosition(feet[0])
    joints.footR.getWorldPosition(feet[1])
    renderer.render(scene, camera)
    if (poseMode || stage || capturing || !selected.length) return
    const marked = new Set<T.Mesh>()
    root.traverseVisible((m) => {
      if (!(m instanceof T.Mesh) || (m.material === metal) !== bare) return
      const { slot, ring, key } = m.userData
      if (!bare && selectedDetail && !key?.startsWith(selectedDetail)) return
      if (selected.includes(slot) && (bare || selectedRing === undefined || ring === selectedRing))
        marked.add(m)
    })
    highlight(root, camera, marked)
  }
  function layout() {
    restorePreview()
    for (const [key, m] of worn) {
      const slot = m.userData.slot
      m.visible =
        (slot.startsWith('hand') && stage !== 1) ||
        (!bare && (stage === 0 || stage === 3 || (stage === 2 && /back|gauntlet|boot/.test(key))))
      m.position.set(0, 0, 0)
      m.scale.setScalar(1)
      if (exploded) {
        if (slot === 'head') m.position.y = 17
        if (slot.startsWith('foot')) m.position.y = -16
        else if (slot.startsWith('hand')) m.position.y = -34
        else if (slot.startsWith('forearm'))
          m.position.y = key.startsWith('ring_')
            ? -7 * Number(key[5])
            : key.startsWith('cap_')
              ? -48
              : key.startsWith('bell_plug_')
                ? -63
                : -18
        else if (slot.startsWith('upper_arm')) m.position.z = 16
        else if (slot !== 'head' || key === 'visor') m.position.z = key.includes('back') ? -21 : 21
      }
    }
  }
  function draw() {
    const w = host.clientWidth,
      h = host.clientHeight
    if (!w || !h) return
    const jetFocus = !!focus && focus === jetSlot && current?.slots[focus]?.tool?.cap !== 'wrench'
    const half = Math.max(exploded ? 129 : 110, ((exploded ? 108 : 92) * h) / w) / zoom
    Object.assign(camera, { left: (-half * w) / h, right: (half * w) / h, top: half, bottom: -half })
    const t = xyz(0, -11, 0)
    if (focus && mounts[focus]) {
      if (focus.startsWith('forearm') && current?.slots[focus].tool)
        mounts[focus].localToWorld(t.set(0, jetFocus ? -53 : -17, 0))
      else {
        mounts[focus].getWorldPosition(t)
        if (focus !== 'head') t.y -= 12
      }
    }
    const angle = jetFocus ? clamp(pitch - 0.58, -1.35, 1.2) : pitch
    camera.position
      .set(-Math.sin(yaw) * Math.cos(angle), Math.sin(angle), Math.cos(yaw) * Math.cos(angle))
      .multiplyScalar(500)
      .add(t)
    camera.lookAt(t)
    camera.updateProjectionMatrix()
    render()
    projectHandles(w, h)
  }
  function projectHandles(w = host.clientWidth, h = host.clientHeight) {
    handles.draw(
      w,
      h,
      (slot, y) => {
        const point = mounts[slot].localToWorld(xyz(0, y)).project(camera)
        return {
          x: ((1 + point.x) * w) / 2,
          y: ((1 - point.y) * h) / 2,
          depth: (point.z * (camera.far - camera.near)) / 2,
        }
      },
      focus,
      !poseMode && !bare && !exploded && !stage,
      h / (camera.top - camera.bottom)
    )
  }
  function resize() {
    if (!host.clientWidth) return
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    renderer.setSize(host.clientWidth, host.clientHeight, false)
    draw()
  }
  new ResizeObserver(resize).observe(host)
  function pose(name = 'stand') {
    for (const g of Object.values(joints)) g.rotation.set(0, 0, 0)
    handles.cancel()
    head.rotation.y = -0.15
    yaw = -0.48
    pitch = 0.075
    zoom = 1
    focus = ''
    for (const s of ['L', 'R']) {
      const left = s === 'L',
        arm = joints['upper_arm' + s],
        fore = joints['forearm' + s]
      arm.rotation.z = (left ? 21 : 22) * rad
      fore.rotation.x = -(left ? 29 : 42) * rad
      joints['thigh' + s].rotation.z = 10 * rad
      joints['foot' + s].rotation.set(0, 10 * rad, -10 * rad)
      if (name === 'wave' && left) {
        arm.rotation.set(0, 1.38, 1.3, 'ZXY')
        fore.rotation.x = -1.56
        yaw = -0.18
      }
      if (name === 'stride') {
        arm.rotation.set(left ? -0.67 : 0.6, 0, 0.23, 'XYZ')
        fore.rotation.x = left ? -0.75 : -0.4
        joints['thigh' + s].rotation.x = left ? 0.58 : -0.48
        joints['shin' + s].rotation.x = left ? 0.85 : 0.23
        torso.rotation.y = 0.34
        head.rotation.y = -0.25
        yaw = -0.71
      }
    }
    layout()
    draw()
  }
  const ray = new T.Raycaster()
  let drag: { x: number; y: number; id: string; travel: number; index?: number; key?: string } | undefined
  const hit = (e: PointerEvent) => {
    const rect = canvas.getBoundingClientRect()
    ray.setFromCamera(
      new T.Vector2(
        ((e.clientX - rect.left) / rect.width) * 2 - 1,
        1 - ((e.clientY - rect.top) / rect.height) * 2
      ),
      camera
    )
    return ray.intersectObject(root).find((h) => h.object.visible)
  }
  canvas.onpointerdown = (e) => {
    if (!e.isPrimary || handles.dragging || e.button !== 0) return
    const target = hit(e)
    const slot: string = target?.object.userData.slot ?? ''
    const index = target?.object.userData.ring
    const tool = current?.slots[slot]?.tool
    if (!poseMode && !bare && !exploded && tool && target) {
      drag = undefined
      if (index !== undefined && !target.object.userData.cap) {
        const local = mounts[slot].worldToLocal(target.point.clone())
        handles.surface(e, slot, index, local.y, tool, Math.hypot(local.x, local.z))
      } else pick(slot, target.object.userData.cap ? jetIndex : undefined)
      return
    }
    canvas.setPointerCapture(e.pointerId)
    drag = {
      x: e.clientX,
      y: e.clientY,
      id: poseMode ? slot.replace('chest_back', 'chest').replace('hand', 'forearm') : slot,
      travel: 0,
      index,
      key: target?.object.userData.key,
    }
  }
  canvas.onpointermove = (e) => {
    if (!e.isPrimary || handles.dragging) return
    if (!drag) {
      const target = poseMode ? undefined : hit(e)?.object.userData
      canvas.style.cursor =
        !bare && !exploded && target?.ring !== undefined && !target.cap ? 'move' : target ? 'pointer' : ''
      return
    }
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y,
      { id } = drag
    drag.travel += Math.hypot(dx, dy)
    drag.x = e.clientX
    drag.y = e.clientY
    const j = joints[id],
      side = id.endsWith('L') ? 1 : -1
    if (!poseMode || !j) {
      yaw += dx * 0.012
      pitch = clamp(pitch + dy * 0.009, -1.2, 1.2)
    } else if (id === 'head' || id === 'chest') {
      j.rotation.y = clamp(j.rotation.y + dx * 0.015, -1, 1)
      if (id === 'head') j.rotation.x = clamp(j.rotation.x + dy * 0.01, -0.4, 0.4)
    } else if (id.startsWith('upper_arm') || id.startsWith('thigh')) {
      j.rotation.z = clamp(
        j.rotation.z + side * dx * 0.012 - dy * 0.008,
        0.05,
        id.startsWith('thigh') ? 1.35 : 1.74
      )
      j.rotation.x = clamp(j.rotation.x + dy * 0.008, -1.2, 0.8)
    } else if (id.startsWith('forearm')) {
      j.rotation.x = clamp(j.rotation.x + dy * 0.017, -1.57, 0.42)
      const arm = joints['upper_arm' + id.at(-1)]
      arm.rotation.z = clamp(arm.rotation.z + side * dx * 0.014, 0.06, 1.74)
    } else if (id.startsWith('shin'))
      j.rotation.x = clamp(j.rotation.x - dy * 0.016 + dx * 0.006, -0.17, 1.57)
    else {
      j.rotation.z = clamp(j.rotation.z + side * dx * 0.014, -0.45, 0.45)
      j.rotation.x = clamp(j.rotation.x + dy * 0.012, -0.45, 0.45)
    }
    draw()
  }
  canvas.onpointerup = () => {
    if (drag && drag.travel < 5 && drag.id && !poseMode) pick(drag.id, drag.index, drag.key)
    drag = undefined
  }
  canvas.onlostpointercapture = () => (drag = undefined)
  canvas.onwheel = (e) => {
    e.preventDefault()
    if (handles.dragging) return
    zoom = clamp(zoom * Math.exp(-e.deltaY * 0.0015), 0.7, 3.5)
    draw()
  }
  pose()
  resize()
  return {
    pose,
    selection(slots: string[], ring?: number, detail = '') {
      const behind = (slot: string, section: string) => slot === 'chest_back' || section === 'shin_back'
      if ((slots[0] !== selected[0] || detail !== selectedDetail) && slots.length && !poseMode && !bare) {
        if (behind(slots[0], detail) && Math.cos(yaw) > 0) yaw += Math.PI
        else if (!behind(slots[0], detail) && behind(selected[0], selectedDetail) && Math.cos(yaw) < 0)
          yaw -= Math.PI
      }
      selectedDetail = detail
      selected = slots
      selectedRing = ring
      draw()
    },
    mode(value: boolean) {
      canvas.setAttribute(
        'aria-label',
        value
          ? '3D robot. Drag a limb to pose or drag the background to rotate.'
          : '3D robot. Click a part to select it. Drag the background to rotate.'
      )
      handles.cancel()
      reveal = undefined
      poseMode = value
      draw()
    },
    expand(value: boolean) {
      handles.cancel()
      reveal = undefined
      exploded = value
      layout()
      draw()
    },
    guide(value: number) {
      stage = value
      layout()
      draw()
    },
    isolate(value: string) {
      handles.cancel()
      focus = value
      zoom = value ? (value === jetSlot ? 2.45 : current?.slots[value]?.tool ? 3.5 : 2.2) : 1
      layout()
      draw()
    },
    skeleton(value: boolean) {
      handles.cancel()
      reveal = undefined
      bare = value
      layout()
      draw()
    },
    redraw: draw,
    get dragging() {
      return handles.dragging
    },
    rings(d: Design | undefined, slot: string, index: number, pending: boolean) {
      if (reveal && !d?.slots[reveal.slot].tool) {
        reveal = undefined
        render()
      }
      handles.configure(d, slot, index, pending)
      const previous = jetSlot
      jetSlot = index === jetIndex && d?.slots[slot]?.tool && d.slots[slot].tool.cap !== 'wrench' ? slot : ''
      if (focus && previous !== jetSlot && (focus === jetSlot || focus === previous)) {
        zoom = focus === jetSlot ? 2.45 : 3.5
        draw()
      } else projectHandles()
    },
    snapshot(view: string) {
      reveal = undefined
      const restore = [yaw, pitch, zoom] as const
      capturing = true
      const old = focus
      try {
        if (view !== 'current') {
          yaw =
            ({ front: 0, back: Math.PI, left: -Math.PI / 2, right: Math.PI / 2 } as Record<string, number>)[
              view
            ] ?? yaw
          pitch = 0.06
          zoom = 1
          focus = ''
        }
        draw()
        const out = document.createElement('canvas')
        const scale = 550 / Math.max(canvas.width, canvas.height)
        out.width = Math.round(canvas.width * scale)
        out.height = Math.round(canvas.height * scale)
        const ctx = out.getContext('2d')!
        ctx.fillStyle = '#292d33'
        ctx.fillRect(0, 0, out.width, out.height)
        ctx.drawImage(canvas, 0, 0, out.width, out.height)
        return out.toDataURL('image/jpeg', 0.9).split(',')[1]
      } finally {
        ;[yaw, pitch, zoom] = restore
        capturing = false
        focus = old
        draw()
      }
    },
    previewOutline(site: Site, slots: string[], target: Shape) {
      if (!current) return
      for (const [key, mesh] of worn) {
        const slot = mesh.userData.slot
        if (!slots.includes(slot) || current.slots[slot].tool) continue
        if (!transient.has(mesh)) {
          transient.set(mesh, { original: mesh.geometry })
          mesh.geometry = mesh.geometry.clone()
        }
        const source = transient.get(mesh)!.original.getAttribute('position')
        const positions = mesh.geometry.getAttribute('position')
        morph(
          site,
          key,
          outlineOf(current.slots[slot]),
          target,
          source.array as Float32Array,
          positions.array as Float32Array
        )
        positions.needsUpdate = true
        mesh.geometry.computeBoundingSphere()
      }
      draw()
    },
    update(d: Design, pieces: Piece[]) {
      handles.cancel()
      restorePreview()
      current = d
      const present = new Set(pieces.map((p) => p.key))
      for (const [key, m] of worn)
        if (!present.has(key)) {
          m.removeFromParent()
          m.material.dispose()
          worn.delete(key)
        }
      const prism = d.base === 'prism'
      surface(metal, d.colors[1], 'frame', prism)
      for (const p of pieces) {
        let m = worn.get(p.key)
        // The same wrench can move from a sleeve's hand slot to a ring stack.
        if (m && m.userData.slot !== p.slot) {
          m.removeFromParent()
          m.material.dispose()
          m = undefined
        }
        if (!m) {
          const material = new T.MeshStandardMaterial()
          const mount = p.key.startsWith('cap_') ? 'forearm' + p.slot.at(-1) : p.slot
          m = put(p.mesh, mounts[mount], material, p.slot)
          worn.set(p.key, m)
        }
        m.userData.key = p.key
        m.userData.cap = p.key.startsWith('cap_wrench_')
        m.userData.ring = p.key.startsWith('ring_')
          ? Number(p.key[5]) - 1
          : p.jetMoves || m.userData.cap
            ? jetIndex
            : undefined
        if (p.jetMoves) m.userData.piece = p
        m.geometry = shape(p.mesh)
        surface(
          m.material,
          p.color,
          p.slot.startsWith('hand') || p.key.startsWith('cap_cannon_') || p.key.startsWith('cap_accelerator_')
            ? 'frame'
            : p.key === 'visor' || p.key.startsWith('bell_plug_')
              ? 'visor'
              : 'shell',
          prism
        )
      }
      layout()
      draw()
    },
  }
}
