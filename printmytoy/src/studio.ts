import { morph } from './morph'
import type { Shape } from './shapes'
import type { Site } from './design'
import * as T from 'three'
import { toCreasedNormals, mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { arrays, load, type MeshData, type Piece } from './assets.ts'
import { defaultJet, jetIndex, toolKeys, type Design, type Tool } from './design.ts'
import { ringHandles } from './handles'
import { jetPreview } from './jet'
import { previewCollar } from './flare'
import { selectionPass } from './selection'
import { Filament, finishOf, upright } from './filament'
import { lightbox } from './lightbox'
import { applyPose, poses, type PoseName } from './poses'
import { ringFrames } from './stack'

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
  finish: (slot: string, tool: Tool) => void,
  filaments: Record<string, Record<string, string>> = {},
  onManualPose?: () => void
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
  // Holds filament colors true while the highlights roll off.
  renderer.toneMapping = T.NeutralToneMapping
  scene.add(new T.HemisphereLight(0xf6f8ff, 0xd8cfc4, 0.62))
  function light(color: number, i: number, x: number, y: number, z: number) {
    const l = new T.DirectionalLight(color, i)
    l.position.set(x, y, z)
    scene.add(l)
    return l
  }
  const sun = light(0xfffaf5, 1.75, -170, 292, 170)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  Object.assign(sun.shadow.camera, { left: -150, right: 150, top: 150, bottom: -150, near: 50, far: 590 })
  sun.shadow.normalBias = 0.11
  sun.shadow.bias = -0.00009
  light(0xc3d4ff, 1.3, 110, 105, -90)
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
  const reflection = lightbox(renderer),
    toSun = xyz()
  const spool = () => new Filament(reflection, toSun)
  const bones: Filament[] = []
  const starterFists: T.Mesh[] = []
  function put(raw: MeshData, parent: T.Group, mat: Filament, slot: string) {
    const mesh = new T.Mesh(shape(raw), mat)
    mesh.castShadow = mesh.receiveShadow = true
    mesh.userData.slot = slot
    parent.add(mesh)
    return mesh
  }
  // Bones all lie flat. Each has its own bed height, so it needs its own material.
  function bone(raw: MeshData, parent: T.Group, slot: string) {
    const mat = spool()
    bones.push(mat)
    const mesh = put(raw, parent, mat, slot)
    mat.lie(upright('bone'), mesh.geometry)
    mesh.userData.bone = true
    return mesh
  }
  function pin(name: string, parent: T.Group, x = 0, y = 0, z = 0) {
    const joint = group(parent, x, y, z)
    joints[name] = joint
    mounts[name] = group(joint)
    return joint
  }
  bone(frame.pelvis, root, 'pelvis')
  mounts.pelvis = group(root)
  const torso = pin('chest', root, 0, 11, -4.4)
  bone(frame.chest, torso, 'chest')
  bone(frame.reactor, torso, 'chest')
  mounts.chest_back = mounts.chest
  pin('head', torso, 0, 52)
  for (const s of ['L', 'R']) {
    const sign = s === 'L' ? 1 : -1,
      armHalf = group(torso),
      legHalf = group(root)
    armHalf.scale.x = legHalf.scale.x = sign
    const arm = pin('upper_arm' + s, armHalf, 26, 33),
      fore = pin('forearm' + s, arm, 0, -36)
    bone(frame.upper_arm, arm, 'upper_arm' + s).rotation.y = Math.PI / 2
    mounts['upper_arm' + s].rotation.y = Math.PI / 2
    bone(frame.forearm, fore, 'forearm' + s)
    const wrist = group(fore, 0, -35.5)
    wrist.rotation.y = Math.PI / 2
    mounts['hand' + s] = wrist
    wrist.scale.x = -1
    const fist = bone(frame.fist, wrist, 'hand' + s)
    fist.visible = false
    starterFists.push(fist)
    const thigh = pin('thigh' + s, legHalf, 15),
      shin = pin('shin' + s, thigh, 0, -44)
    bone(frame.thigh, thigh, 'thigh' + s).rotation.y = Math.PI / 2
    bone(frame.shin, shin, 'shin' + s)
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
  const worn = new Map<string, T.Mesh<T.BufferGeometry, Filament>>()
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
    toSun.copy(sun.position).transformDirection(camera.matrixWorldInverse)
    renderer.render(scene, camera)
    if (poseMode || stage || capturing || !selected.length) return
    const marked = new Set<T.Mesh>()
    root.traverseVisible((m) => {
      if (!(m instanceof T.Mesh) || !!m.userData.bone !== bare) return
      const { slot, ring, key } = m.userData
      if (!bare && selectedDetail && !key?.startsWith(selectedDetail)) return
      if (selected.includes(slot) && (bare || selectedRing === undefined || ring === selectedRing))
        marked.add(m)
    })
    highlight(root, camera, marked)
  }
  const poseBounds = new T.Box3()
  let measuredYaw: number, measuredPitch: number
  let preset: PoseName = 'stand'
  let playback: { start: number; frame: number; phase: number } | undefined
  function layout() {
    restorePreview()
    for (const fist of starterFists) fist.visible = stage === 1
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
    measurePose()
  }
  function measurePose() {
    measuredYaw = yaw
    measuredPitch = pitch
    // Fit the whole loop once so the camera stays still while the limbs move.
    const view = new T.Matrix4().makeRotationFromEuler(new T.Euler(pitch, yaw, 0))
    const transform = new T.Matrix4()
    const box = new T.Box3()
    poseBounds.makeEmpty()
    const samples = playback ? 16 : 1
    for (let i = 0; i < samples; i++) {
      if (playback) applyPose(joints, preset, i / samples)
      root.updateMatrixWorld()
      root.traverseVisible((mesh) => {
        if (!(mesh instanceof T.Mesh)) return
        if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox()
        transform.multiplyMatrices(view, mesh.matrixWorld)
        poseBounds.union(box.copy(mesh.geometry.boundingBox).applyMatrix4(transform))
      })
    }
    if (playback) applyPose(joints, preset, playback.phase)
  }
  const onCover = () => document.body.dataset.page === 'home'
  function draw() {
    const w = host.clientWidth,
      h = host.clientHeight
    if (!w || !h) return
    // Bounds are in camera space. Orbit, part selection and snapshots can all change the view.
    if (yaw !== measuredYaw || pitch !== measuredPitch) measurePose()
    const jetFocus = !!focus && focus === jetSlot && current?.slots[focus]?.tool?.cap !== 'wrench'
    // Lift the center half as far as the raised hand, keeping the feet in frame.
    const height = exploded ? 129 : 110
    const lift = focus ? 0 : Math.max(0, (poseBounds.max.y + 19 - height) / 2)
    // The right edge shares space with the view controls.
    const clearWidth = Math.max((2 * w) / 3, w - 160)
    const half =
      Math.max(
        height + lift,
        ((exploded ? 108 : 92) * h) / w,
        focus ? 0 : ((6 - poseBounds.min.x) * h) / w,
        focus ? 0 : ((6 + poseBounds.max.x) * h) / clearWidth
      ) / zoom
    Object.assign(camera, { left: (-half * w) / h, right: (half * w) / h, top: half, bottom: -half })
    const t = xyz(0, -11 + lift, 0)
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
    camera.updateMatrixWorld() // Filament highlights read the new view before the renderer runs.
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
  function step(time: number) {
    if (!playback) return
    playback.phase = (Math.max(0, time - playback.start) / (1000 * poses[preset].seconds)) % 1
    applyPose(joints, preset, playback.phase)
    if (focus) draw()
    else render()
    playback.frame = requestAnimationFrame(step)
  }
  function stopPlayback() {
    if (playback) cancelAnimationFrame(playback.frame)
    playback = undefined
  }
  function animate(value: boolean) {
    if (value === !!playback) return
    if (value) {
      playback = { start: performance.now(), frame: requestAnimationFrame(step), phase: 0 }
    } else {
      stopPlayback()
      applyPose(joints, preset)
    }
    measurePose()
    draw()
  }
  function pose(name: PoseName = 'stand') {
    handles.cancel()
    preset = name
    if (playback) {
      playback.start = performance.now()
      playback.phase = 0
    }
    yaw = applyPose(joints, name).yaw
    pitch = 0.075
    zoom = 1
    focus = ''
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
  // Pointer down has already picked the part. Reserve vertical drags for posing
  // only on articulated parts, leaving the paper and torso free to scroll.
  const posingLimb = (id: string) => poseMode && joints[id] && id !== 'chest' && id !== 'pelvis'
  canvas.addEventListener(
    'touchstart',
    (e) => {
      if (onCover() && e.cancelable && e.touches.length === 1 && drag && posingLimb(drag.id))
        e.preventDefault()
    },
    { passive: false }
  )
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
    if (
      e.pointerType === 'touch' &&
      onCover() &&
      !posingLimb(id) &&
      !drag.travel &&
      Math.abs(dy) > Math.abs(dx)
    )
      return
    if (!dx && !dy) return
    if (!drag.travel && poseMode && joints[id]) {
      stopPlayback() // Keep the exact joint angles under the pointer.
      onManualPose?.()
    }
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
    if (poseMode && j) measurePose()
    draw()
  }
  canvas.onpointerup = () => {
    if (drag && drag.travel < 5 && drag.id && !poseMode) pick(drag.id, drag.index, drag.key)
    drag = undefined
  }
  canvas.onlostpointercapture = () => (drag = undefined)
  canvas.onwheel = (e) => {
    if (onCover() && !e.ctrlKey && !e.metaKey) return
    e.preventDefault()
    if (handles.dragging) return
    zoom = clamp(zoom * Math.exp(-e.deltaY * 0.0015), 0.7, 3.5)
    draw()
  }
  pose()
  resize()
  return {
    pose,
    animate,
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
          current.slots[slot].shape ?? {},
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
      const named = (color: string) =>
        Object.entries(filaments[d.base] ?? {}).find(([c]) => c.toLowerCase() === color.toLowerCase())?.[1]
      for (const mat of bones) mat.load(d.colors[1], finishOf(named(d.colors[1]), 'frame'))
      for (const p of pieces) {
        let m = worn.get(p.key)
        // The same wrench can move from a sleeve's hand slot to a ring stack.
        if (m && m.userData.slot !== p.slot) {
          m.removeFromParent()
          m.material.dispose()
          m = undefined
        }
        if (!m) {
          const material = spool()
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
        m.material.lie(upright(p.key), m.geometry)
        const role =
          p.slot.startsWith('hand') || p.key.startsWith('cap_cannon_') || p.key.startsWith('cap_accelerator_')
            ? 'frame'
            : p.key === 'visor' || p.key.startsWith('bell_plug_')
              ? 'visor'
              : 'shell'
        m.material.load(p.color, finishOf(named(p.color), role))
      }
      layout()
      draw()
    },
  }
}
