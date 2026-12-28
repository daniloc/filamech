import test from 'node:test'
import assert from 'node:assert/strict'
import { Euler, Quaternion } from 'three'
import { applyPose, poses } from '../src/poses.ts'

const joints = [
  'head',
  'chest',
  ...['L', 'R'].flatMap((side) =>
    ['upper_arm', 'forearm', 'thigh', 'shin', 'foot'].map((part) => part + side)
  ),
]
const rig = () => Object.fromEntries(joints.map((id) => [id, { rotation: new Euler() }]))
const rotations = (robot) => joints.map((id) => robot[id].rotation.toArray())

test('Each preset gives the robot a distinct pose, independent of camera angle', () => {
  const robot = rig()
  const seen = new Set()
  for (const [name, pose] of Object.entries(poses)) {
    for (const id of Object.keys(pose.joints)) assert.ok(id in robot, name + ': ' + id)
    applyPose(robot, name)
    const key = JSON.stringify(rotations(robot))
    assert.ok(!seen.has(key), pose.label)
    seen.add(key)
  }
})

test('Switching presets clears manual adjustments and the raised arms’ rotation order', () => {
  const robot = rig()
  for (const name of Object.keys(poses)) {
    applyPose(robot, 'cheer')
    robot.shinR.rotation.x = 1.2
    robot.head.rotation.y = -0.9
    applyPose(robot, name)
    const fresh = rig()
    applyPose(fresh, name)
    assert.deepEqual(rotations(robot), rotations(fresh), name)
  }
})

test('Every animation moves, loops back to its preset and samples independently of frame rate', () => {
  const robot = rig()
  for (const [name, pose] of Object.entries(poses)) {
    assert.ok(pose.seconds > 0 && Number.isFinite(pose.seconds), name)
    applyPose(robot, name)
    const still = rotations(robot)
    applyPose(robot, name, 0.25)
    const quarter = rotations(robot)
    assert.notDeepEqual(quarter, still, name)
    for (let i = 0; i <= 60; i++) applyPose(robot, name, i / 60)
    assert.deepEqual(rotations(robot), still, name)
    for (let i = 0; i <= 6; i++) applyPose(robot, name, i / 24)
    assert.deepEqual(rotations(robot), quarter, name)
    applyPose(robot, name)
    assert.deepEqual(rotations(robot), still, name)
  }
})

test('No joint jumps when an animation crosses the loop boundary', () => {
  const robot = rig()
  const orientations = () => joints.map((id) => new Quaternion().setFromEuler(robot[id].rotation))
  for (const name of Object.keys(poses)) {
    applyPose(robot, name)
    const still = orientations()
    for (const phase of [1 - 1e-6, 1e-6]) {
      applyPose(robot, name, phase)
      orientations().forEach((q, i) => assert.ok(q.angleTo(still[i]) < 1e-4, name + ' ' + joints[i]))
    }
  }
})

test('Walk and run exchange the leading leg and opposite arm every half cycle', () => {
  const robot = rig()
  for (const name of ['walk', 'stride']) {
    applyPose(robot, name)
    const leg = robot.thighL.rotation.x
    const arm = robot.upper_armL.rotation.x
    assert.ok(leg * arm < 0)
    applyPose(robot, name, 0.5)
    assert.ok(Math.abs(robot.thighR.rotation.x - leg) < 1e-9)
    assert.ok(Math.abs(robot.upper_armR.rotation.x - arm) < 1e-9)
  }
})
