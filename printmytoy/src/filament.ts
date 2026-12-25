import * as T from 'three'
import lay from './lay.json'

// Makes a mesh look printed. The lines follow the way each part really lies on the bed, at the real
// 0.2 mm, so a boot printed on its side has upright lines and a helmet has rings round its face.
export type Finish = 'silk' | 'dual' | 'metallic' | 'pearl' | 'matte' | 'plain' | 'clear'

const print = 2 / 3 // printed mm in a design unit, S in armature/scale.py
const ways = { flat: [0, 0, 1], stand: [0, 1, 0], headfirst: [0, -1, 0] }
export function upright(key: string) {
  const name = key.replace(/_(left|right)$/, '').replace(/^ring_\d+$/, 'ring')
  return new T.Vector3(...ways[((lay as Record<string, string>)[name] ?? 'flat') as keyof typeof ways])
}

// Filament names in a recipe say what to buy. A color picked in the editor has no name yet, so it
// is shown as the good stuff: silk armor on a metallic frame.
export function finishOf(name: string | undefined, role: 'frame' | 'shell' | 'visor'): Finish {
  if (/silk/i.test(name ?? '')) return /[a-z][-–][a-z]/i.test(name!) ? 'dual' : 'silk'
  if (/pearl/i.test(name ?? '')) return 'pearl'
  if (/metallic|sparkle/i.test(name ?? '')) return 'metallic'
  if (/matte/i.test(name ?? '')) return 'matte'
  if (role === 'visor') return 'clear'
  return name ? 'plain' : role === 'frame' ? 'metallic' : 'silk'
}

const looks = {
  silk: { metalness: 0.55, roughness: 0.28, anisotropy: 0.7, clearcoat: 0.6, clearcoatRoughness: 0.26 },
  dual: { metalness: 0.72, roughness: 0.27, anisotropy: 0.7, clearcoat: 0.6, clearcoatRoughness: 0.28 },
  metallic: { metalness: 0.86, roughness: 0.32, anisotropy: 0.55, clearcoat: 0.3, clearcoatRoughness: 0.3 },
  pearl: { metalness: 0.9, roughness: 0.3, anisotropy: 0.62, clearcoat: 0.22, clearcoatRoughness: 0.26 },
  matte: { metalness: 0, roughness: 0.6, anisotropy: 0.3, clearcoat: 0, clearcoatRoughness: 1 },
  plain: { metalness: 0, roughness: 0.42, anisotropy: 0.4, clearcoat: 0.3, clearcoatRoughness: 0.35 },
  clear: { metalness: 0, roughness: 0.2, anisotropy: 0.3, clearcoat: 0.6, clearcoatRoughness: 0.12 },
}

const pars = /* glsl */ `
  varying vec3 vPrint;
  varying vec3 vUp;
  uniform vec3 uUp;
  uniform vec2 uBed;       // height of the bed, then of the top, in design units
  uniform vec3 uMiddle;
  uniform vec3 uSun;       // toward the key light, in view space
  float groove, glint;
  float hash1(float n) { return fract(sin(n * 91.345) * 47453.545); }
  vec3 hash3(vec3 p) {
    p = fract(p * vec3(.1031, .1030, .0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.xxy + p.yxx) * p.zyx);
  }
  // One bead of plastic: x tilts the surface up or down, y is the dark line where two beads meet.
  vec2 bead(float t, float sharp) {
    float p = fract(t) - .5, id = floor(t);
    float round = mix(sin(p * 6.2832), 2. * p, sharp);
    // Layers never line up perfectly. That unevenness is what the eye catches from a distance.
    return vec2(round + .32 * (hash1(id) - .5), smoothstep(.55, 1., abs(2. * p)));
  }
  // Lines finer than about four pixels beat against the screen. Show every second or fourth one instead.
  vec3 beads(float t, float perPixel) {
    float lod = max(0., log2(max(perPixel, 1e-5) * 4.4));
    float a = floor(lod), k = smoothstep(.25, 1., lod - a), sharp = .75 * (1. - smoothstep(0., 1., lod));
    return vec3(mix(bead(t * exp2(-a), sharp), bead(t * exp2(-a - 1.), sharp), k), lod);
  }
  // Mica flakes frozen in the plastic, each a tiny mirror at its own angle. Most are dark at any
  // moment. The few that face a light flash, and they change over as the robot turns.
  float flakes(vec3 at, float size, vec3 n, float spread) {
    vec3 cell = floor(at / size), pick = hash3(cell + 7.), place = hash3(cell + 31.);
    vec3 off = fract(at / size) - .5 - (place - .5) * .4;
    vec3 mirror = normalize(n + (pick - .5) * spread), eye = normalize(vViewPosition);
    vec3 back = reflect(-eye, mirror);
    float lit = smoothstep(.93, .99, dot(back, uSun))
      + .8 * smoothstep(.94, .99, dot(back, normalize(vec3(.88, .22, .42))))
      + .6 * smoothstep(.94, .99, dot(back, normalize(vec3(-.95, .1, .3))))
      + .7 * smoothstep(.94, .99, dot(back, normalize(vec3(0., .97, .25))));
    return lit * (1. - smoothstep(.22, .42, length(off))) * (.35 + 1.3 * place.x * place.x);
  }
  // Flakes never get smaller than a pixel or two, or they would average away to nothing.
  float sparkle(float size, vec3 n, float spread) {
    vec3 at = vPrint * ${print.toFixed(6)};
    float pixel = length(vec2(dFdx(vViewPosition.x), dFdy(vViewPosition.x))) * ${print.toFixed(6)};
    float lod = max(0., log2(pixel * 2.6 / size)), a = floor(lod);
    return mix(flakes(at, size * exp2(a), n, spread), flakes(at + 5., size * exp2(a + 1.), n, spread), lod - a);
  }
`

const surface = /* glsl */ `
  float faceDirection = gl_FrontFacing ? 1. : -1.;
  vec3 normal = normalize(vNormal);
  vec3 nonPerturbedNormal = normal;
  vec3 bedUp = normalize(vUp);
  float slope = dot(normal, bedUp);
  vec3 across = bedUp - normal * slope;
  across = length(across) > .02 ? normalize(across) : normalize(cross(normal, vec3(.31, .9, .2)));
  float height = (dot(vPrint, uUp) - uBed.x) * ${print.toFixed(6)};
  float layers = height / .2;
  vec3 wall = beads(layers, length(vec2(dFdx(layers), dFdy(layers))));

  // Flat tops show the diagonal strokes that filled them. The face that touched the plate has its grain.
  float level = smoothstep(.975, .995, abs(slope));
  vec3 side = abs(uUp.y) > .5 ? vec3(.7071, 0., .7071) : vec3(.7071, .7071, 0.);
  float strokes = dot(vPrint, side) * ${(print / 0.42).toFixed(6)};
  vec2 strokeGrad = vec2(dFdx(strokes), dFdy(strokes));
  vec3 fill = beads(strokes, length(strokeGrad));
  vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition);
  vec3 strokeWay = dpx * strokeGrad.x + dpy * strokeGrad.y;
  strokeWay -= normal * dot(normal, strokeWay);
  strokeWay = length(strokeWay) > 1e-6 ? normalize(strokeWay) : across;
  float onPlate = level * step(slope, 0.) * (1. - smoothstep(.1, .3, height));

  float fade = 1. - .11 * min(wall.z, 4.);
  vec3 tilt = across * wall.x * .3 * fade * (1. - level) + strokeWay * fill.x * .13 * (level - onPlate);
  groove = mix(wall.y * fade, fill.y * .55, level) * (1. - onPlate);
  if (onPlate > 0.) {
    vec3 cell = floor(vPrint * 3.4);
    tilt += (hash3(cell) - .5) * .28 * onPlate;
  }

  // Every loop of a layer starts somewhere, and leaves a pimple there. These kits scatter them.
  vec3 arm = vPrint - uMiddle;
  vec2 round2 = abs(uUp.y) > .5 ? arm.xz : arm.xy;
  float turn = atan(round2.y, round2.x) - 6.28318 * hash1(floor(layers) + uMiddle.y);
  float away = abs(mod(turn + 3.14159, 6.28318) - 3.14159) * length(round2) * ${print.toFixed(6)};
  float seam = (1. - smoothstep(.1, .42, away)) * (1. - level) * (1. - smoothstep(.2, 1.3, wall.z));
  tilt += cross(normal, across) * seam * .35;
  normal = normalize(normal + tilt);

  vec3 grain = normalize(mix(across, strokeWay, level));
  mat3 tbn = mat3(grain, normalize(cross(nonPerturbedNormal, grain)), normal);
`

const colors: Record<Finish, string> = {
  silk: 'glint = 1.8 * sparkle(.09, normal, 1.4);',
  // Two colors run side by side in one strand, so each side of a part shows a different one.
  dual: /* glsl */ `
    float lean = nonPerturbedNormal.x + .34 * nonPerturbedNormal.y + .3 * (1. - facing);
    vec3 other = vec3(diffuseColor.r * .3, diffuseColor.b * 1.1, diffuseColor.b * .92);
    diffuseColor.rgb = mix(diffuseColor.rgb * vec3(.8, .9, 1.35), other, smoothstep(-.4, .5, lean + .22 * wall.x));
    glint = 1.8 * sparkle(.09, normal, 1.4);
  `,
  metallic: /* glsl */ `
    glint = 2.2 * sparkle(.14, normal, 1.9) + 1.1 * sparkle(.08, normal, 1.3);
  `,
  // Pearl pigment is a thin film, so the color slides from blue through teal to green as it turns.
  pearl: /* glsl */ `
    float film = 1. - facing + .25 * nonPerturbedNormal.x + .12 * wall.x;
    diffuseColor.rgb = mix(diffuseColor.rgb * 1.5, diffuseColor.rgb * vec3(1., 2.1, 1.25), smoothstep(.4, 1., film));
    diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.7, .85, 1.5), smoothstep(.25, -.2, film) * .7);
    glint = 1.9 * sparkle(.1, normal, 1.7) + 1.1 * sparkle(.07, normal, 1.1);
  `,
  matte: '',
  plain: '',
  clear: /* glsl */ `
    totalEmissiveRadiance += diffuseColor.rgb * (.1 + .3 * pow(1. - facing, 1.5));
  `,
}

export class Filament extends T.MeshPhysicalMaterial {
  private look: Finish = 'silk'
  private own = {
    uUp: { value: new T.Vector3(0, 0, 1) },
    uBed: { value: new T.Vector2() },
    uMiddle: { value: new T.Vector3() },
    uSun: { value: new T.Vector3(0, 0, 1) },
  }
  constructor(envMap: T.Texture, sun: T.Vector3) {
    super({ envMap })
    this.own.uSun.value = sun
    this.customProgramCacheKey = () => 'filament-' + this.look
    this.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, this.own)
      shader.vertexShader =
        'varying vec3 vPrint; varying vec3 vUp; uniform vec3 uUp;\n' +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          `#include <begin_vertex>
           vPrint = position;
           vUp = mat3(modelViewMatrix) * uUp;`
        )
      shader.fragmentShader = shader.fragmentShader
        .replace('void main() {', pars + '\nvoid main() {')
        .replace(
          '#include <normal_fragment_begin>',
          surface +
            `float facing = saturate(dot(nonPerturbedNormal, normalize(vViewPosition)));
             glint = 0.;` +
            colors[this.look] +
            `diffuseColor.rgb *= 1. - .3 * groove;
             roughnessFactor = min(1., roughnessFactor + .12 * groove + .25 * onPlate + .1 * hash1(floor(layers / 3.)) * (1. - level));`
        )
        .replace('#include <normal_fragment_maps>', '')
        // The gloss is the top of the same beads, not a lacquer over them.
        .replace(
          '#include <clearcoat_normal_fragment_begin>',
          'vec3 clearcoatNormal = normalize(mix(nonPerturbedNormal, normal, .6));'
        )
        .replace(
          '#include <opaque_fragment>',
          `outgoingLight += glint * (.35 + 1.4 * diffuseColor.rgb);
           #include <opaque_fragment>`
        )
    }
  }
  /** Say which way up the part printed, and where the plate was. */
  lie(up: T.Vector3, geometry: T.BufferGeometry) {
    geometry.computeBoundingBox()
    const { min, max } = geometry.boundingBox!
    const ends = [min.dot(up), max.dot(up)]
    this.own.uUp.value.copy(up)
    this.own.uBed.value.set(Math.min(...ends), Math.max(...ends))
    geometry.boundingBox!.getCenter(this.own.uMiddle.value)
  }
  load(color: string, finish: Finish) {
    Object.assign(this, looks[finish])
    this.color.set(color)
    // Pigment hides the pearl in pale filament. White silk is satin, not a mirror.
    const { r, g, b } = this.color
    this.metalness *= 1 - 0.4 * Math.max(0.35 * r + 0.55 * g + 0.1 * b - 0.12, 0) ** 0.7
    if (finish !== this.look) this.needsUpdate = true
    this.look = finish
  }
}
