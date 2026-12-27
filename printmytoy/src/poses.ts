import type { Euler } from 'three'

type Joint = 'head' | 'chest' | `${'upper_arm' | 'forearm' | 'thigh' | 'shin' | 'foot'}${'L' | 'R'}`
// Local rotations in radians. The rig mirrors the right side.
type Rotation = [x: number, y?: number, z?: number, order?: 'ZXY']
type Rotations = Partial<Record<Joint, Rotation>>
type Pose = { label: string; yaw: number; seconds: number; joints: Rotations }
type Rig = Record<string, { rotation: Euler }>

const rad = Math.PI / 180
const standing: Rotations = {
  head: [0, -0.15],
  upper_armL: [0, 0, 24 * rad], // Clear the widest cannon at the thigh.
  upper_armR: [0, 0, 22 * rad],
  forearmL: [-29 * rad],
  forearmR: [-42 * rad],
  thighL: [0, 0, 10 * rad],
  thighR: [0, 0, 10 * rad],
  footL: [0, 10 * rad, -10 * rad],
  footR: [0, 10 * rad, -10 * rad],
}

export const poses = {
  stand: { label: 'Stand', yaw: -0.48, seconds: 4.8, joints: standing },
  wave: {
    label: 'Wave',
    yaw: -0.18,
    seconds: 1.15,
    joints: { upper_armL: [0, 1.38, 1.3, 'ZXY'], forearmL: [-1.56] },
  },
  arms: {
    label: 'Arms out',
    yaw: -0.12,
    seconds: 2.4,
    joints: {
      head: [0],
      upper_armL: [0, 0, Math.PI / 2],
      upper_armR: [0, 0, Math.PI / 2],
      forearmL: [0],
      forearmR: [0],
    },
  },
  cheer: {
    label: 'Cheer',
    yaw: -0.28,
    seconds: 1.05,
    joints: {
      head: [-0.2],
      upper_armL: [0, 1.4, 1.7, 'ZXY'],
      upper_armR: [0, 1.4, 1.7, 'ZXY'],
      forearmL: [-1.05],
      forearmR: [-1.05],
    },
  },
  dance: {
    label: 'Dance',
    yaw: -0.32,
    seconds: 1.6,
    joints: {
      chest: [0, 0.12],
      head: [0.08, -0.36, -0.18],
      upper_armL: [0, 1.5, 1.64, 'ZXY'],
      upper_armR: [0, -1.5, 1.64, 'ZXY'],
      forearmL: [-1.54],
      forearmR: [-1.54],
      thighR: [-1.12, 0, 0.36],
      shinR: [1.26],
      footR: [0.31, 0, -0.3],
    },
  },
  walk: {
    label: 'Walk',
    yaw: 1.23,
    seconds: 1.3,
    joints: {
      chest: [0, 0.16],
      head: [0, -0.29],
      upper_armL: [0.56, 0, 0.19],
      upper_armR: [-0.54, 0, 0.19],
      forearmL: [-0.12],
      forearmR: [-0.36],
      thighL: [-0.37, 0, 0.1],
      thighR: [0.26, 0, 0.1],
      shinL: [0.12],
      shinR: [0.3],
      footL: [0.22, 0, -0.1],
      footR: [-0.15, 0, -0.1],
    },
  },
  stride: {
    label: 'Run',
    yaw: -0.71,
    seconds: 0.84,
    joints: {
      chest: [0, 0.34],
      head: [0, -0.25],
      upper_armL: [-0.67, 0, 0.23],
      upper_armR: [0.6, 0, 0.23],
      forearmL: [-0.75],
      forearmR: [-0.4],
      thighL: [0.58, 0, 10 * rad],
      thighR: [-0.48, 0, 10 * rad],
      shinL: [0.85],
      shinR: [0.23],
    },
  },
  guard: {
    label: 'Guard',
    yaw: -0.04,
    seconds: 2,
    joints: {
      chest: [0, 0.06],
      head: [0.12, -0.06],
      upper_armL: [-0.92, -0.04, 0.3],
      upper_armR: [-0.84, -0.08, 0.26],
      forearmL: [-1.54],
      forearmR: [-1.5],
      thighL: [0.05, 0, 0.25],
      thighR: [-0.32, 0, 0.25],
      shinL: [0.24],
      shinR: [0.38],
      footL: [-0.26, 0.22, -0.25],
      footR: [-0.06, 0.1, -0.25],
    },
  },
  punch: {
    label: 'Punch',
    yaw: -0.78,
    seconds: 1.4,
    joints: {
      chest: [0, 0.05],
      head: [0, -0.15],
      upper_armL: [0.1, -0.15, 0.58],
      upper_armR: [-1.19, 0, 0.16],
      forearmL: [-1.45],
      forearmR: [-0.48],
      thighL: [0.26, 0, 0.23],
      thighR: [-0.4, 0, 0.23],
      shinL: [0.1],
      shinR: [0.48],
      footL: [-0.18, 0.2, -0.23],
      footR: [-0.08, 0.08, -0.23],
    },
  },
  kick: {
    label: 'Kick',
    yaw: -0.74,
    seconds: 1.65,
    joints: {
      chest: [0, 0.16],
      head: [0.12, -0.16],
      upper_armL: [-0.52, 0, 0.6],
      upper_armR: [0.6, 0, 0.64],
      forearmL: [-1.05],
      forearmR: [-0.33],
      thighR: [-1.18, 0, 0.14],
      footR: [0.25, 0, -0.14],
    },
  },
} satisfies Record<string, Pose>

export type PoseName = keyof typeof poses

// Phase is the fraction of one loop. Sample from the preset, never from the last frame.
export function applyPose(joints: Rig, name: PoseName, phase = 0) {
  const pose: Pose = poses[name]
  const rotations: Record<string, Rotation> = { ...standing, ...pose.joints }
  // Always reset omitted joints and the Euler order after a drag or another preset.
  for (const [id, joint] of Object.entries(joints)) {
    const [x, y = 0, z = 0, order = 'XYZ'] = rotations[id] ?? [0]
    joint.rotation.set(x, y, z, order)
  }
  if (phase % 1) move(joints, name, phase * 2 * Math.PI)
  return pose
}

function move(joints: Rig, name: PoseName, angle: number) {
  const swing = Math.sin(angle)
  const beat = Math.cos(angle)
  const bend = (1 - beat) / 2
  const head = joints.head.rotation,
    chest = joints.chest.rotation
  const left = joints.upper_armL.rotation,
    right = joints.upper_armR.rotation
  const elbowL = joints.forearmL.rotation,
    elbowR = joints.forearmR.rotation
  switch (name) {
    case 'stand':
      head.y += 0.46 * swing
      head.x += 0.07 * Math.sin(angle * 2)
      chest.y += 0.08 * swing
      left.z += 0.07 * bend
      elbowR.x -= 0.12 * bend
      break
    case 'wave':
      left.z += 0.22 * swing
      elbowL.x += 0.52 * bend
      head.y += 0.24 * bend
      break
    case 'arms':
      left.z -= 1.05 * bend
      right.z = left.z
      elbowL.x = elbowR.x = -0.24 * bend
      head.x = 0.12 * bend
      break
    case 'cheer':
      left.z -= 0.68 * bend
      right.z = left.z
      elbowL.x -= 0.42 * bend
      elbowR.x = elbowL.x
      head.x += 0.26 * bend
      break
    case 'dance':
      left.y *= beat
      right.y *= beat
      head.z *= beat
      head.y *= beat
      chest.y *= beat
      for (const side of ['L', 'R']) {
        const lift = Math.max(0, side === 'R' ? beat : -beat) ** 2
        joints['thigh' + side].rotation.set(-1.12 * lift, 0, 10 * rad + (0.36 - 10 * rad) * lift)
        joints['shin' + side].rotation.x = 1.26 * lift
        joints['foot' + side].rotation.set(
          0.31 * lift,
          10 * rad * (1 - lift),
          -10 * rad - (0.3 - 10 * rad) * lift
        )
      }
      break
    case 'walk':
    case 'stride': {
      const run = name === 'stride'
      // Trade sides each half-cycle. Fold the passing knee while the planted leg straightens.
      for (const part of ['upper_arm', 'forearm', 'thigh', 'shin', 'foot']) {
        const a = joints[part + 'L'].rotation,
          b = joints[part + 'R'].rotation
        const delta = (b.x - a.x) * bend
        a.x += delta
        b.x -= delta
      }
      const first = run ? 'L' : 'R'
      for (const side of ['L', 'R']) {
        const passing = side === first ? swing : -swing
        const lift = Math.max(0, passing) ** 2,
          plant = Math.min(0, passing) ** 2
        joints['thigh' + side].rotation.x -= (run ? 0.88 : 0.4) * lift + 0.08 * plant
        joints['shin' + side].rotation.x += (run ? 0.87 : 0.55) * lift - (run ? 0.45 : 0.15) * plant
        joints['foot' + side].rotation.x -= 0.24 * lift
        joints['upper_arm' + side].rotation.z += 0.31 * swing ** 2
      }
      head.y += chest.y * (1 - beat)
      chest.y *= beat
      break
    }
    case 'guard':
      chest.y += 0.18 * swing
      head.y -= 0.18 * swing
      head.z += 0.12 * swing
      left.x += 0.17 * swing
      right.x -= 0.17 * swing
      elbowL.x += 0.24 * bend
      elbowR.x += 0.24 * bend
      break
    case 'punch': {
      // A brief extension followed by a longer recovery in guard.
      const pull = 1 - (1 - bend) ** 3
      right.x += 1.2 * pull
      right.z += 0.32 * pull
      elbowR.x -= 1.02 * pull
      left.x -= 0.72 * pull
      chest.y -= 0.4 * pull
      head.y += 0.4 * pull
      break
    }
    case 'kick':
      joints.thighR.rotation.x += 1.08 * bend
      joints.shinR.rotation.x = 1.5 * (1 - (1 - bend) ** 3) - 1.08 * bend
      joints.footR.rotation.x -= 0.44 * bend
      right.x -= 1.14 * bend
      elbowR.x -= 0.7 * bend
      left.x += 0.48 * bend
      break
  }
}
