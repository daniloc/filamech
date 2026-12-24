// Generate self-contained, printable technical plates from the canonical meshes.
import { readFileSync, writeFileSync } from 'node:fs'
import { Matrix4, Vector3, MathUtils } from 'three'
import { STLLoader } from 'three/addons/loaders/STLLoader.js'
import { arrays, load, inventory } from '../src/assets.ts'
import { fresh } from '../src/design.ts'
import { view } from './ink.mjs'
globalThis.fetch = async (path) => new Response(readFileSync('public' + path))
const catalog = JSON.parse(readFileSync('public/kits/catalog.json'))
const frame = Object.fromEntries(Object.entries(await load('frame.bin')).map(([key, m]) => [key, arrays(m)]))
const turn = Math.PI / 2
const move = (x = 0, y = 0, z = 0) => new Matrix4().makeTranslation(x, y, z)
const ry = (a) => new Matrix4().makeRotationY(a)
const rz = (a) => new Matrix4().makeRotationZ(a)
const mirror = (x = 1, y = 1, z = 1) => new Matrix4().makeScale(x, y, z)
const combine = (...matrices) => matrices.reduce((m, next) => m.multiply(next), new Matrix4())
const path = (d, width = 1.5, extra = '') =>
  `<path d="${d}" stroke="#202224" stroke-width="${width}" fill="none" ${extra}/>`
const label = (x, y, s, size = 19, anchor = 'middle') =>
  `<text x="${x}" y="${y}" font-family="Helvetica,Arial,sans-serif" font-size="${size}" font-weight="bold" letter-spacing="1" text-anchor="${anchor}" fill="#191b1d">${s}</text>`
const arrow = (a, b) => path(`M${a}L${b}`, 3, 'marker-end="url(#tip)"')
const dot = ([x, y]) =>
  `<circle cx="${x}" cy="${y}" r="4.5" stroke="white" stroke-width="1.5" fill="#181a1c"/>`
const leader = (a, b, c) => path(`M${a}L${b}L${c}`) + dot(c)
const rule = (d) => path(d, 1, 'opacity=".5" stroke-dasharray="5 5"')
const tag = (x, y, name) =>
  `<rect x="${x}" y="${y}" width="32" height="32" fill="#191b1d"/><text x="${x + 16}" y="${y + 23}" font-family="Helvetica,Arial,sans-serif" font-weight="bold" font-size="20" text-anchor="middle" fill="white">${name}</text>`
function sheet(id, step, drawing, width = 900, height = 620) {
  writeFileSync(
    `public/kits/${id}/guide-${step}.svg`,
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">
  <defs><marker id="tip" markerWidth="6" markerHeight="6" orient="auto" refX="5" refY="3"><path d="M0 0L6 3L0 6L1.4 3Z" fill="#191b1d"/></marker></defs>
  ${drawing}</svg>`
  )
}
// All tool meshes use the core origin. Separate only along the slide axis.
function stack(kit, side, exploded = false) {
  const parts = Object.keys(kit)
    .filter((k) => k.startsWith('ring_') && k.endsWith('_' + side))
    .sort()
  parts.push(side === 'left' ? 'cap_cannon_left' : 'cap_wrench_right')
  if (side === 'left') parts.push('bell_plug_left')
  return parts.map((name, i) => [kit[name], move(0, exploded ? -55 - i * 19 : 0)])
}
function toolDrawing(kit, side, rect) {
  const row = view([[frame.forearm], ...stack(kit, side, true)], rect, [0.32, -0.28, 1], [1, 0, 0])
  return row.image + arrow(row.at(0, -47, 0), row.at(0, -37, 0))
}
function assembled(kit) {
  const chest = move(0, 11, -4.4)
  const pieces = [
    [frame.pelvis],
    [frame.chest, chest],
    [frame.reactor, chest],
    [kit.pelvis_front],
    [kit.pelvis_back],
    [kit.chest_front, chest],
    [kit.chest_back, chest],
    [kit.head_for_visor, move(0, 63, -4.4)],
    [kit.visor, move(0, 63, -4.4)],
  ]
  for (const sign of [-1, 1]) {
    const name = sign === 1 ? 'left' : 'right'
    const arm = combine(mirror(sign), move(26, 44, -4.4), rz(0.42))
    const fore = combine(arm, move(0, -36), new Matrix4().makeRotationX(-0.26))
    const leg = combine(mirror(sign), move(15), rz(0.14))
    const shin = combine(leg, move(0, -44))
    pieces.push(
      [frame.upper_arm, combine(arm, ry(turn))],
      [kit['shoulder_' + name], combine(arm, ry(turn))],
      [frame.forearm, fore],
      ...(kit['ring_1_' + name]
        ? stack(kit, name).map(([mesh]) => [mesh, fore])
        : [
            [kit['gauntlet_' + name], fore],
            [kit['fist_' + name], combine(fore, move(0, -35.5), ry(turn), mirror(-1))],
          ]),
      [frame.thigh, combine(leg, ry(turn))],
      [frame.shin, shin],
      [kit['boot_' + name], combine(shin, move(0, -44), rz(-0.14), ry(-turn + 0.15), mirror(1, 1, -1))]
    )
    for (const side of ['front', 'back'])
      pieces.push([kit['thigh_' + side + '_' + name], leg], [kit['shin_' + side + '_' + name], shin])
  }
  return pieces
}
function layout(robot, kit) {
  const file = readFileSync('public/kits/' + robot.id + '/robot.stl')
  const geo = new STLLoader().parse(file.buffer.slice(file.byteOffset, file.byteOffset + file.length))
  geo.computeBoundingBox()
  const { min, max } = geo.boundingBox
  const plate = view(
    [[{ positions: geo.attributes.position.array }]],
    [57, 89, 456, 415],
    [0.46, -1, 1.6],
    [0, 0, 1],
    0.75
  )
  const corners = [
    [min.x - 4, min.y - 4],
    [max.x + 4, min.y - 4],
    [max.x + 4, max.y + 4],
    [min.x - 4, max.y + 4],
  ].map(([x, y]) => plate.at(x, y, 0))
  const [a, b, c] = corners
  const robotView = view(assembled(kit), [548, 32, 344, 514], [0.44, 0.23, 1])
  return (
    path('M' + corners.join('L') + 'Z', 2) +
    path(`M${a}v8L${b[0]} ${b[1] + 8}L${c[0]} ${c[1] + 8}v-8M${b}v8`, 2) +
    plate.image +
    robotView.image +
    label(274, 576, 'ONE PLATE   /   ' + robot.pieces + ' PIECES', 21) +
    label(720, 576, 'ASSEMBLED', 21)
  )
}
// Two independent removals share one timeline. Re-project the moving solids
// against the fixed shell and bone for each pose, including the hidden edges.
function removal(view, aid, tab, leader) {
  const frames = []
  const rest = tab ? 0.78 : 3.48
  const duration = 6.7
  const stroke = tab ? 1.04 : 1.36
  const release = 0.78
  const fps = 25
  for (let i = 0; i / fps < stroke + release; i++) {
    const time = i / fps
    const swing = Math.min(1, time / stroke)
    const t = Math.max(0, (time - stroke) / release)
    const flex = Math.sin(swing * 3.5 * Math.PI) * (0.23 + 0.36 * swing)
    // Lift the raised end off the underside (-Z) as the strap pivots
    // around the ball end. In this view +X projects toward screen left.
    const peel = MathUtils.smoothstep(swing, 0, 0.72)
    const released = MathUtils.smoothstep(swing, tab ? 0.29 : 0.82, 1)
    const position = tab
      ? combine(move(0, -22.65, -3.5), rz(-0.34 * peel - 1.4 * t), ry(-0.55 * peel), move(0, 22.65, 3.5))
      : combine(
          move(3 * t, -10 * t, -14 * t * t),
          move(0, 3, 10),
          new Matrix4().makeRotationX(0.19 * flex + 1.15 * t),
          rz(-flex - 1.65 * t),
          ry(0.8 * flex + 2.35 * t),
          move(0, -3, -10)
        )
    const opacity = 1 - Math.max(0, (t - 0.38) / 0.62)
    // Pin the contact edge during the first flex. Let the grip lead, then
    // progressively release the rest of the strip before the free fall.
    const positions = aid.positions.slice()
    const vertex = new Vector3(),
      target = new Vector3()
    for (let j = 0; j < positions.length; j += 3) {
      vertex.fromArray(aid.positions, j)
      const freedom = tab
        ? MathUtils.smoothstep(vertex.y, -22.65, -20)
        : MathUtils.smoothstep(-vertex.y, -3, 5)
      target.copy(vertex).applyMatrix4(position)
      vertex.lerp(target, freedom + (1 - freedom) * released)
      if (tab) {
        // Move the whole tab equally as it comes off, so it can't stretch
        // across the ball. Let it fall only after it clears the ball.
        vertex.x += 7.8 * released + 0.45 * t
        vertex.y += 0.85 * released - 10 * t * t
        vertex.z -= 1.5 * released + t
      }
      vertex.toArray(positions, j)
    }
    const layer = view.overlay({ positions, indices: aid.indices })
    const start = (rest + time) / duration,
      end = (rest + time + 1 / fps) / duration
    const values = i === 0 ? '1;0;1;1' : '0;1;0;0'
    const times = i === 0 ? `0;${end};0.94;1` : `0;${start};${end};1`
    frames.push(
      `<g opacity="${opacity.toFixed(3)}"><g opacity="${i ? 0 : 1}"><animate attributeName="opacity" calcMode="discrete" values="${values}" keyTimes="${times}" dur="${duration}s" repeatCount="indefinite"/>${layer}</g></g>`
    )
  }
  return (
    frames.join('') +
    `<g><animate attributeName="opacity" dur="${duration}s" repeatCount="indefinite" values="1;1;0;0;1" keyTimes="0;${(rest - 0.25) / duration};${rest / duration};.94;1"/>${leader}</g>`
  )
}
async function cleanup(id) {
  const [arm, grip] = (await load('tab.bin')).map(arrays)
  const [shell, aid] = (await load(id + '/cleanup.bin')).map(arrays)
  const tab = view([[arm]], [30, 78, 380, 424], [-0.55, -0.35, -1], [0, 1, 0])
  const web = view([[shell]], [475, 68, 393, 446], [1, -0.86, 0.68], [0, 0, 1])
  const fixed =
    rule('M450 28V592') +
    tab.image +
    web.image +
    tag(24, 18, 'A') +
    label(72, 42, 'BALL TABS   ×11', 21, 'start') +
    tag(478, 18, 'B') +
    label(526, 42, 'PEG SUPPORTS', 21, 'start') +
    label(336, 447, 'BALL', 18, 'start') +
    leader([388, 457], [321, 457], tab.at(-3, -24, -2.5)) +
    label(468, 167, 'PEG', 18, 'start') +
    leader([468, 178], [532, 178], web.at(1, -2, 13)) +
    label(224, 577, 'PEEL OUTWARD', 19) +
    label(676, 577, 'KEEP BOTH PRONGS', 19)
  const gripLabel =
    arrow([166, 374], [64, 374]) +
    label(329, 271, 'GRIP', 18, 'start') +
    leader([383, 282], [327, 282], tab.at(-4.3, -19.85, -2.1))
  const webLabel =
    label(470, 378, 'WEB', 18, 'start') + leader([470, 387], [528, 387], web.at(0.35, -0.7, 7.4))
  sheet(id, 'motion', fixed + removal(tab, grip, true, gripLabel) + removal(web, aid, false, webLabel))
  return fixed + tab.overlay(grip) + gripLabel + web.overlay(aid) + webLabel
}
function skeleton() {
  // A cup opens along the bone's local +Y axis. Align that axis with
  // the ball neck during insertion. The hanging pose is only possible
  // after seating the ball. Project each arrow from the same joint axis.
  const chest = move(0, 55, -4.4)
  const parts = [[frame.chest, chest], [frame.reactor, chest], [frame.pelvis]]
  const joints = []
  function insert(name, bone, mount, labelY) {
    const gap = 26
    const pose = combine(mount, move(0, -gap))
    const at = (distance) => new Vector3(0, -distance, 0).applyMatrix4(mount).toArray()
    parts.push([bone, pose])
    joints.push({ name, labelY, start: at(gap - 6), end: at(8), center: at(gap / 2) })
    return pose
  }
  for (const sign of [-1, 1]) {
    const outward = combine(mirror(sign), rz(turn), ry(turn))
    const shoulder = combine(chest, move(sign * 26, 33), outward)
    const arm = insert('SHOULDER', frame.upper_arm, shoulder, 46)
    insert('ELBOW', frame.forearm, combine(arm, move(0, -36), ry(-turn)), 46)
    const hip = combine(move(sign * 15), outward)
    const thigh = insert('HIP', frame.thigh, hip, 327)
    insert('KNEE', frame.shin, combine(thigh, move(0, -44), ry(-turn)), 327)
  }
  const full = view(parts, [8, 0, 884, 334], [0, 0.93, 1])
  const elbow = view(
    [
      [frame.upper_arm, ry(turn)],
      [frame.forearm, move(0, -58)],
    ],
    [28, 401, 390, 157],
    [0.4, 0.1, 1],
    [1, 0, 0]
  )
  const waist = view(
    [
      [frame.chest, move(0, 42, -4.4)],
      [frame.pelvis, combine(move(0, 0, -1), ry(turn), move(0, 0, 1))],
    ],
    [570, 356, 302, 250],
    [0.46, 0.23, 1]
  )
  return (
    full.image +
    joints
      .map(
        ({ start, end, center, name, labelY }) =>
          arrow(full.at(...start), full.at(...end)) +
          (center[0] < 0 ? label(full.at(...center)[0], labelY, name, 17) : '')
      )
      .join('') +
    // The waist needs a quarter turn. Show the insertion only in detail B.
    rule('M450 183V211') +
    rule('M12 348H888M450 360V606') +
    tag(18, 364, 'A') +
    label(66, 388, 'BALL INTO CUP', 21, 'start') +
    elbow.image +
    arrow(elbow.at(0, -52, 0), elbow.at(0, -43, 0)) +
    label(112, 425, 'BALL', 17) +
    leader([112, 435], [164, 435], elbow.at(0, -36, 5)) +
    label(319, 584, 'CUP', 17) +
    leader([319, 564], [274, 564], elbow.at(-4, -60, 4)) +
    tag(468, 364, 'B') +
    label(516, 388, 'WAIST LOCK', 21, 'start') +
    waist.image +
    arrow(waist.at(0, 26, 0), waist.at(0, 39, 0)) +
    path('M685 541 C611 566 757 584 762 549', 3, 'marker-end="url(#tip)"') +
    label(820, 560, '90°', 21)
  )
}
function fitting(kit) {
  const arm = kit.ring_1_left
    ? null
    : view(
        [
          [frame.forearm],
          [kit.gauntlet_left, move(0, -54)],
          [kit.fist_left, combine(move(0, -125), ry(turn), mirror(-1))],
        ],
        [16, 58, 416, 217],
        [0.47, 0.3, 1],
        [1, 0, 0]
      )
  const chest = view(
    [[kit.chest_back, move(0, 0, -55)], [frame.chest], [frame.reactor], [kit.chest_front, move(0, 0, 55)]],
    [458, 62, 432, 226],
    [-1, 0.43, 0.56]
  )
  const leg = view(
    [[kit.shin_back_left, move(0, 0, -42)], [frame.shin], [kit.shin_front_left, move(0, 0, 42)]],
    [15, 370, 418, 224],
    [-1, 0.34, 0.55]
  )
  const head = view(
    [[kit.head_for_visor], [kit.visor, move(0, 0, 36)]],
    [476, 395, 392, 180],
    [-1, 0.42, 0.68]
  )
  return (
    rule('M450 8V610M12 308H888') +
    tag(18, 12, 'A') +
    (arm
      ? label(66, 36, 'CUFF THEN HAND', 20, 'start') +
        arm.image +
        arrow(arm.at(0, -51, 0), arm.at(0, -39, 0)) +
        arrow(arm.at(0, -106, 0), arm.at(0, -94, 0))
      : label(66, 36, 'COLLAR FIRST   /   TURN CAP 90°', 19, 'start') +
        label(28, 119, 'L', 20) +
        toolDrawing(kit, 'left', [52, 52, 382, 114]) +
        label(28, 242, 'R', 20) +
        toolDrawing(kit, 'right', [52, 180, 382, 114])) +
    tag(470, 12, 'B') +
    label(518, 36, 'BACK THEN CHEST', 20, 'start') +
    chest.image +
    arrow(chest.at(0, 20, -45), chest.at(0, 20, -26)) +
    arrow(chest.at(0, 20, 43), chest.at(0, 20, 22)) +
    tag(18, 326, 'C') +
    label(66, 350, 'REAR THEN FRONT', 20, 'start') +
    leg.image +
    arrow(leg.at(0, -21, -34), leg.at(0, -21, -12)) +
    arrow(leg.at(0, -21, 29), leg.at(0, -21, 12)) +
    tag(470, 326, 'D') +
    label(518, 350, 'PRESS IN VISOR', 20, 'start') +
    head.image +
    arrow(head.at(0, 8, 38), head.at(0, 8, 22))
  )
}
// Companion assembly drawings for the paper under the interactive model.
// Each robot gets its own projections, using the same kit as the guide.
function plates(id, kit) {
  const part = (mesh, rect, eye, transform) => view([[mesh, transform]], rect, eye, [0, 1, 0], 0.85).image
  const ref = (x, y, n) =>
    '<circle cx="' +
    x +
    '" cy="' +
    y +
    '" r="16" fill="none" stroke="#191b1d" stroke-width="1.7"/>' +
    label(x, y + 6, n, 16)
  const line = (a, b) => path('M' + a + 'L' + b, 1.5, 'stroke-dasharray="8 5"')
  const left = [-0.84, 0.55, 1],
    right = [0.85, 0.55, 1]
  const head = part(kit.head_for_visor, [566, 50, 149, 128], left)
  const visor = part(kit.visor, [735, 120, 81, 66], left)
  const exploded =
    line([383, 26], [383, 736]) +
    line([19, 261], [817, 261]) +
    line([19, 521], [817, 521]) +
    line([174, 62], [412, 164]) +
    line([530, 58], [816, 176]) +
    head +
    visor +
    arrow([746, 135], [704, 117]) +
    leader([751, 43], [720, 43], [677, 89]) +
    ref(769, 43, '01') +
    leader([783, 220], [783, 200], [775, 158]) +
    ref(783, 237, '02') +
    part(kit.shoulder_left, [12, 82, 141, 132], right, rz(-0.27)) +
    part(frame.upper_arm, [199, 98, 95, 154], right, rz(-0.27)) +
    arrow([162, 153], [204, 168]) +
    ref(58, 45, '03') +
    leader([75, 45], [99, 45], [102, 120]) +
    part(kit.chest_front, [270, 248, 240, 217], right) +
    line([44, 307], [330, 446]) +
    part(frame.forearm, [115, 304, 134, 186], left, rz(-0.28)) +
    part(kit.gauntlet_left ?? kit.cap_cannon_left, [601, 304, 156, 180], left, rz(0.29)) +
    line([614, 276], [770, 508]) +
    ref(691, 291, '04') +
    leader([674, 291], [646, 291], [645, 357]) +
    part(kit.shin_front_left, [53, 542, 128, 178], right, rz(-0.22)) +
    part(frame.shin, [227, 547, 107, 201], right, rz(-0.22)) +
    arrow([182, 615], [238, 634]) +
    ref(37, 740, '05') +
    leader([54, 740], [81, 740], [105, 676]) +
    line([539, 531], [784, 678]) +
    part(kit.boot_left, [618, 554, 191, 160], [0.6, 0.53, 1], ry(-0.24)) +
    ref(758, 744, '06') +
    leader([741, 744], [686, 744], [697, 670])
  sheet(id, 'parts', exploded, 840, 780)
  if (kit.ring_1_left) {
    sheet(id, 'strip', toolDrawing(kit, 'left', [5, 9, 490, 118]), 500, 135)
    return
  }
  const arm = view(
    [
      [frame.forearm],
      [kit.gauntlet_left, move(0, -56)],
      [kit.fist_left, combine(move(0, -122), ry(turn), mirror(-1))],
    ],
    [5, 12, 490, 110],
    [0.46, 0.62, 1],
    [1, 0, 0]
  )
  const strip =
    arm.image + arrow(arm.at(0, -47, 0), arm.at(0, -37, 0)) + arrow(arm.at(0, -119, 0), arm.at(0, -105, 0))
  sheet(id, 'strip', strip, 500, 135)
}

const bones = skeleton()
for (const robot of catalog.robots) {
  const kit = Object.fromEntries((await inventory(fresh(robot), catalog)).map((p) => [p.key, arrays(p.mesh)]))
  plates(robot.id, kit)
  sheet(robot.id, 1, layout(robot, kit))
  sheet(robot.id, 2, await cleanup(robot.id))
  sheet(robot.id, 3, bones)
  sheet(robot.id, 4, fitting(kit))
}
