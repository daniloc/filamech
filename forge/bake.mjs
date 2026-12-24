// node forge/bake.mjs <folder> <name...>: writes cannons as STLs, one per piece, for the tests. A name is a preset, or a number that seeds surprise(),
// and may be followed by a whole-cannon edit: hero:fat, 7:facet.
import {readFileSync, writeFileSync} from "node:fs";
import Module from "./vendor/manifold.js";

const wasm = await Module(); wasm.setup();
globalThis.window = globalThis; (0, eval)(readFileSync(new URL("./parts.js", import.meta.url), "utf8"));
const C = await import("./cannon.js");            // it reads its sizes from parts.js
const read = p => { const b = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer; return new wasm.Manifold(new wasm.Mesh({numProp: 3, vertProperties: Float32Array.from(new Int16Array(b(p.v)), v => v / 400), triVerts: Uint32Array.from(new Uint16Array(b(p.f)))})); };
const fixed = {cutter: read(FORGE.cutter), ribs: read(FORGE.ribs), post: read(FORGE.post)};
const seeded = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const edits = {fat: d => C.swell(d, .5, 1.5), thin: d => C.swell(C.swell(d, .5, .6), 1, 1.5), flare: d => C.stretch(C.swell(d, 0, 1.6), 80), stub: d => C.stretch(C.swell(d, 0, .5), 40), facet: d => C.facet(d, 9), rows: d => C.facet(d, 12),
               whole: d => C.clean({...d, cut: false})};
const v1 = d => "cannon1:" + btoa(JSON.stringify(JSON.parse(atob(C.encode(d).slice(8))).toSpliced(2, 1)));     // the same design as a code from before the sleeve could be cut
const [, , folder, ...names] = process.argv;
for (const n of names) {
  const [from, how] = n.split(":"), start = C.clean(C.PRESETS[from] || C.surprise(seeded(+from))), d = how ? edits[how](start) : start, t = performance.now(), made = C.pieces(wasm, fixed, d), ms = performance.now() - t, c = C.clean(d);
  for (const p of made) {
    const problem = C.checkContact(p);
    if (problem) throw Error(n + " " + problem);
  }
  for (const p of made) writeFileSync(`${folder}/${n.replace(":", "-")}-${p.name}.stl`, C.stl(p.solid.getMesh()));
  // low: where each piece's bed is in the elbow's frame, to put the STL back on the arm
  console.log(JSON.stringify({name: n, ms: Math.round(ms), pieces: made.map(p => ({name: p.name, low: p.solid.boundingBox().min[1]})), clear: C.clearAt(c),
                              same: C.encode(C.decode(C.encode(c))) === C.encode(c), old: C.encode(C.decode(v1(c))) === C.encode({...c, cut: true})}));
}
