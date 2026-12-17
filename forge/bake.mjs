// node forge/bake.mjs <folder> <name...>: writes cannons as STLs, for the tests. A name is a preset, or a number that seeds surprise(),
// and may be followed by a whole-cannon edit: hero:fat, 7:facet.
import {readFileSync, writeFileSync} from "node:fs";
import Module from "./vendor/manifold.js";
import * as C from "./cannon.js";

const wasm = await Module(); wasm.setup();
globalThis.window = {}; (0, eval)(readFileSync(new URL("./parts.js", import.meta.url), "utf8"));
const read = p => { const b = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer; return new wasm.Mesh({numProp: 3, vertProperties: Float32Array.from(new Int16Array(b(p.v)), v => v / 400), triVerts: Uint32Array.from(new Uint16Array(b(p.f)))}); };
const cutter = new wasm.Manifold(read(window.FORGE.cutter));
const seeded = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const edits = {fat: d => C.swell(d, .5, 1.5), thin: d => C.swell(C.swell(d, .5, .6), 1, 1.5), flare: d => C.stretch(C.swell(d, 0, 1.6), 80), stub: d => C.stretch(C.swell(d, 0, .5), 40), facet: d => C.facet(d, 9), rows: d => C.facet(d, 12)};
const [, , folder, ...names] = process.argv;
for (const n of names) {
  const [from, how] = n.split(":"), start = C.clean(C.PRESETS[from] || C.surprise(seeded(+from))), d = how ? edits[how](start) : start, t = performance.now(), m = C.solid(wasm, cutter, d), ms = performance.now() - t;
  writeFileSync(`${folder}/${n.replace(":", "-")}.stl`, C.stl(m.getMesh()));
  console.log(JSON.stringify({name: n, ms: Math.round(ms), tris: m.numTri(), volume: Math.round(m.volume()), clear: C.clearAt(C.clean(d)), same: C.encode(C.decode(C.encode(C.clean(d)))) === C.encode(C.clean(d))}));
}
