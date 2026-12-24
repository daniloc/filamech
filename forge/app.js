// The forge's page: draws the cannon, puts grips on its rings and turns drags and sliders into designs. The shape itself is cannon.js.
import * as THREE from "three";
import {OrbitControls} from "three/addons/controls/OrbitControls.js";
import Module from "./vendor/manifold.js";
import * as C from "./cannon.js";

const $ = id => document.getElementById(id), rad = Math.PI / 180, mm = v => (v * C.S).toFixed(1) + " mm";      // designs are in design units; people read printed millimetres
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const KEY = "cannon-forge-1", remember = v => { try { localStorage.setItem(KEY, v); } catch {} }, recall = () => { try { return localStorage.getItem(KEY); } catch { return null; } };

let design = C.clean(C.PRESETS.sleek), chosen = -1, wasm, fixed, current = [];   // chosen: a band, or -1 for the whole cannon; current: the pieces

// ---------------------------------------------------------------- scene

const renderer = new THREE.WebGLRenderer({antialias: true}); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; $("stage").prepend(renderer.domElement);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(28, 1, 5, 2000), orbit = new OrbitControls(cam, renderer.domElement);
orbit.enableDamping = !matchMedia("(prefers-reduced-motion:reduce)").matches; orbit.minDistance = 70; orbit.maxDistance = 500; orbit.enablePan = false;
const key = new THREE.DirectionalLight(0xffffff, 2.7), rim = new THREE.DirectionalLight(0xcfe2ff, 1.1);
key.position.set(-60, 120, 90); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, {left: -90, right: 90, top: 90, bottom: -90, near: 10, far: 400}); key.shadow.normalBias = .25; rim.position.set(80, 30, -100);
scene.add(new THREE.HemisphereLight(0xffffff, 0x8394a0, 1.35), key, rim);
// the elbow's +y runs to the right, so the muzzle points left and the elbow's front faces you
const bench = new THREE.Group(); bench.rotation.z = -Math.PI / 2; scene.add(bench);
const band = {value: new THREE.Vector2(1, 0)}, tint = {value: new THREE.Color()};
const metals = [0, 1].map(() => new THREE.MeshStandardMaterial({roughness: .42})), bone = new THREE.MeshStandardMaterial({roughness: .55}), lineMat = new THREE.LineBasicMaterial({transparent: true, opacity: .55});
// every other piece is a shade apart, so the cuts read
const paint = c => { metals[0].color.set(c); const hsl = metals[1].color.set(c).getHSL({}); metals[1].color.offsetHSL(0, 0, hsl.l > .55 ? -.2 : .2); };
for (const metal of metals) metal.onBeforeCompile = s => {       // lights up the chosen band without cutting the mesh apart
  Object.assign(s.uniforms, {uBand: band, uTint: tint});
  s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying float vBandY;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvBandY=position.y;");
  s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying float vBandY;uniform vec2 uBand;uniform vec3 uTint;").replace("#include <color_fragment>", "#include <color_fragment>\ndiffuseColor.rgb=mix(diffuseColor.rgb,uTint,.42*step(uBand.x,vBandY)*step(vBandY,uBand.y));");
};
const barrel = new THREE.Group(), arm = new THREE.Group(), lines = new THREE.Group();
bench.add(barrel, arm, lines);

const raw = p => { const b = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer; return {numProp: 3, vertProperties: Float32Array.from(new Int16Array(b(p.v)), v => v / 400), triVerts: Uint32Array.from(new Uint16Array(b(p.f)))}; };
function geometry(m, sharp = 28) {     // a Manifold, with creases of at least `sharp` degrees kept crisp
  const n = m.calculateNormals(sharp), g = n.getMesh(), buf = new THREE.InterleavedBuffer(g.vertProperties, g.numProp), out = new THREE.BufferGeometry(); n.delete();
  out.setAttribute("position", new THREE.InterleavedBufferAttribute(buf, 3, 0)); out.setAttribute("normal", new THREE.InterleavedBufferAttribute(buf, 3, 3)); out.setIndex(new THREE.BufferAttribute(g.triVerts, 1)); return out;
}

function theme() { scene.background = new THREE.Color(css("--sheet")); bone.color.set(css("--bone")); tint.value.set(css("--grip")); lineMat.color.set(css("--ink")); dirty = true; }
new MutationObserver(theme).observe(document.documentElement, {attributes: true, attributeFilter: ["data-theme"]}); matchMedia("(prefers-color-scheme:dark)").addEventListener("change", theme);

// ---------------------------------------------------------------- building

let dirty = true, stale = true;
function rebuild() {
  stale = false;
  for (const p of current) p.solid.delete(); current = C.pieces(wasm, fixed, design);
  for (const o of barrel.children) o.geometry.dispose(); barrel.clear();
  current.forEach((p, i) => { const mesh = new THREE.Mesh(geometry(p.solid, design.bands.some(b => b.sides) ? 8 : 28), metals[i % 2]); mesh.castShadow = mesh.receiveShadow = true; barrel.add(mesh); });
  const list = C.stack(design), ys = C.rings(design);
  lines.children.forEach(l => l.geometry.dispose()); lines.clear();
  for (const y of ys.slice(1, -1)) {
    const at = list.filter(o => Math.abs(o.y - y) < .02), o = at[0] || list.reduce((a, b) => Math.abs(b.y - y) < Math.abs(a.y - y) ? b : a);
    const pts = o.r.map((r, k) => { const a = k * 2 * Math.PI / o.r.length + o.turn, v = Math.max(r, ...at.map(q => q.r[k])) + (list.gems.length ? .2 : .06); return new THREE.Vector3(v * Math.cos(a), y, v * Math.sin(a)); });
    lines.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts), lineMat));
  }
  const grams = current.reduce((s, p) => s + p.solid.volume(), 0) * C.S ** 3 * 1.27e-3 * .72;         // walls and 15% infill come to about this share of solid
  $("stats").textContent = `${(C.length(design) * C.S).toFixed(0)} mm long in ${current.length} pieces, roughly ${grams.toFixed(0)} g. Hold the arm ${C.clearAt(design)}° out to clear the hip.`;
  dirty = true;
}

// ---------------------------------------------------------------- changing the design

const past = [], future = [];
let before = null;                                  // the design when a drag or a slider move began
function change(next, live = false) {
  if (live) before ??= design;
  else { past.push(before ?? design); before = null; future.length = 0; if (past.length > 200) past.shift(); }
  design = next; chosen = Math.min(chosen, design.bands.length - 1); stale = true; sync();
  if (!live) remember(C.encode(design));
}
const settle = () => { if (before) { const now = design; design = before; before = null; if (C.encode(now) !== C.encode(design)) change(now); } };
const step = (from, to) => { if (!from.length) return; settle(); to.push(design); design = from.pop(); chosen = Math.min(chosen, design.bands.length - 1); stale = true; remember(C.encode(design)); sync(); };
const edit = f => { const d = structuredClone(design); f(d); return C.clean(d); };
const each = (d, f) => (chosen < 0 ? d.bands : [d.bands[chosen]]).forEach(f);

// ---------------------------------------------------------------- panel

for (const [k, p] of Object.entries(C.PRESETS)) { const b = document.createElement("button"); b.className = "b"; b.textContent = p.label; b.onclick = () => { chosen = -1; change(C.clean(p)); frame(); }; $("presets").append(b); }
$("surprise").onclick = () => { chosen = -1; change(C.surprise()); frame(); };
$("undo").onclick = () => step(past, future); $("redo").onclick = () => step(future, past);
addEventListener("keydown", e => {
  if (/TEXTAREA/.test(e.target.tagName)) return;
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "z") { e.preventDefault(); e.shiftKey ? step(future, past) : step(past, future); }
  if (e.key === "Escape" && chosen >= 0) { chosen = -1; sync(); }
});
function segments(id, name, options, pick) {
  for (const [value, text] of options) {
    const l = document.createElement("label"), i = document.createElement("input"), s = document.createElement("span");
    Object.assign(i, {type: "radio", name, value, id: `${id}-${value}`}); i.onchange = () => pick(value); s.textContent = text; l.append(i, s); $(id).append(l);
  }
}
segments("sides", "sides", C.SIDES.map(n => [n, n || "Smooth"]), n => change(edit(d => each(d, b => { b.sides = n; }))));
segments("join", "join", [["flow", "Flow"], ["crisp", "Crisp"], ["step", "Step"]], j => change(edit(d => { d.bands[chosen].join = j; })));
segments("scope", "scope", [["whole", "Whole cannon"], ["band", "One band"]], v => { chosen = v === "whole" ? -1 : design.bands.reduce((m, b, i, all) => b.len > all[m].len ? i : m, 0); sync(); });
$("prev").onclick = () => { chosen--; sync(); }; $("next").onclick = () => { chosen++; sync(); };
$("rows").oninput = e => change(C.facet(before ?? design, +e.target.value), true);
$("stagger").onchange = e => change(chosen < 0 && e.target.checked ? C.facet(design, 6) : edit(d => each(d, b => { b.stagger = e.target.checked; if (b.stagger && !b.sides) b.sides = 8; })));

const sliders = {
  boxy: {get: b => b.boxy, show: v => Math.round(v * 100) + "%", set: (b, v) => { b.boxy = v; }},
  twist: {get: b => b.twist, show: v => `${Math.round(v)}°/cm`, set: (b, v) => { b.twist = v; if (v) b.stagger = false; }},
  w0: {get: b => 2 * b.w0, show: mm, whole: null, set: (b, v) => { b.w0 = v / 2; }, apply: v => C.widen(design, chosen, v / 2, 1)},
  w1: {get: b => 2 * b.w1, show: mm, whole: null, apply: v => C.widen(design, chosen + 1, v / 2, -1)},
};
for (const [id, s] of Object.entries(sliders)) $(id).oninput = e => { const v = +e.target.value; change(s.apply ? s.apply(v) : edit(d => each(d, b => s.set(b, v))), true); };
$("len").oninput = e => { const v = +e.target.value; change(chosen < 0 ? C.stretch(before ?? design, v) : edit(d => { d.bands[chosen].len = v; }), true); };
$("bore").oninput = e => change(edit(d => { d.bore = e.target.value / 2; }), true); $("depth").oninput = e => change(edit(d => { d.depth = +e.target.value; }), true);
for (const i of document.querySelectorAll("input[type=range]")) i.addEventListener("change", settle);
$("split").onclick = () => change(C.split(design, chosen)); $("remove").onclick = () => change(C.remove(design, chosen));
$("bend").oninput = () => { $("bend-v").textContent = $("bend").value + "°"; arm.rotation.x = $("bend").value * rad; dirty = true; };
$("arm").onchange = () => { arm.visible = $("arm").checked; dirty = true; };
$("cut").onchange = e => change(edit(d => { d.cut = e.target.checked; }));
$("color").oninput = () => { paint($("color").value); remember(C.encode(design)); dirty = true; try { localStorage.setItem(KEY + "-color", $("color").value); } catch {} };

/** Make every control say what the design says. */
function sync() {
  const B = design.bands, whole = chosen < 0, b = whole ? B[0] : B[chosen], same = f => B.every(x => f(x) === f(B[0]));
  $("scope-whole").checked = whole; $("scope-band").checked = !whole; lines.visible = !whole;
  $("which").textContent = `Band ${chosen + 1} of ${B.length}`; $("prev").disabled = chosen < 1; $("next").disabled = chosen > B.length - 2;
  $("hint").textContent = whole ? "Drag a grip to reshape the barrel. Pull the muzzle forward to lengthen it. Click the cannon to work on one band." : "Drag a ring out to widen it, or along the barrel to move it. Double-click to split. Click outside the cannon to go back to all of it.";
  $("rows-f").hidden = !whole || !B.some(x => x.stagger); $("rows").value = B.length; $("rows-v").textContent = B.length;
  for (const [id, s] of Object.entries(sliders)) { const mixed = whole && !same(s.get); $(id).value = s.get(b); $(id + "-v").textContent = mixed ? "mixed" : s.show(s.get(b)); }
  for (const i of document.querySelectorAll("#sides input")) i.checked = (!whole || same(x => x.sides)) && +i.value === b.sides;
  for (const i of document.querySelectorAll("#join input")) i.checked = i.value === b.join;
  $("stagger").checked = b.stagger; $("stagger").indeterminate = whole && !same(x => x.stagger);
  $("len-l").textContent = whole ? "Total length" : "Length"; Object.assign($("len"), whole ? {min: C.SHORTEST, max: C.LONGEST} : {min: C.MIN_LEN, max: 50}); $("len").value = whole ? C.length(design) : b.len; $("len-v").textContent = mm(whole ? C.length(design) : b.len);
  for (const e of document.querySelectorAll(".one")) e.hidden = whole;
  $("join-f").hidden = whole || chosen === B.length - 1; $("remove").disabled = B.length < 2; $("split").disabled = b.len < 2 * C.MIN_LEN;
  $("bore").value = 2 * design.bore; $("bore-v").textContent = design.bore ? mm(2 * design.bore) : "closed"; $("depth").value = design.depth; $("depth-v").textContent = mm(design.depth);
  $("cut").checked = design.cut; $("undo").disabled = !past.length && !before; $("redo").disabled = !future.length;
  const ys = C.rings(design); band.value.set(whole ? 1 : ys[chosen], whole ? 0 : ys[chosen + 1]); dirty = true;
  layGrips();
}

// ---------------------------------------------------------------- grips

// three on the whole cannon (muzzle, middle, elbow end), or the two ends of the chosen band
let grips = [];
const wanted = () => {
  const L = C.length(design), ys = C.rings(design), b = design.bands[chosen];
  if (!b) return [[0, "Muzzle"], [.5, "Middle"], [1, "Elbow end"]].map(([at, name]) => ({at, name, slides: at === 0, side: 0, y: ys[0] + at * L, w: C.widthAt(design, ys[0] + at * L)}));
  return [{i: chosen, side: 1, w: b.w0}, {i: chosen + 1, side: b.join === "step" && chosen < design.bands.length - 1 ? -1 : 0, w: b.w1}]
    .map(g => ({...g, at: null, y: ys[g.i], slides: g.i < design.bands.length, name: g.i === 0 ? "Muzzle" : g.i === design.bands.length ? "Elbow end" : `Ring ${g.i}`}));
};
const wider = (d, g, w, k) => g.at === null ? C.widen(d, g.i, w * k, g.side) : C.swell(d, g.at, k);
const along = (d, g, by) => g.at === null ? C.slide(d, g.i, C.rings(d)[g.i] + by) : C.stretch(d, C.length(d) - by);
function layGrips() {
  const want = wanted();
  while (grips.length > want.length) grips.pop().el.remove();
  while (grips.length < want.length) {
    const el = document.createElement("button"), tag = document.createElement("span"), g = {el, tag}; el.className = "grip"; el.type = "button"; el.append(tag); $("grips").append(el); grips.push(g);
    el.onpointerdown = e => { e.preventDefault(); el.focus({preventScroll: true}); el.setPointerCapture(e.pointerId); el.classList.add("on"); g.drag = {x: e.clientX, y: e.clientY, from: design, w: g.w, at: aim(e), way: null}; };
    el.onpointermove = e => { if (g.drag) pull(e, g); };
    el.onpointerup = el.onpointercancel = () => { if (g.drag) { g.drag = null; el.classList.remove("on"); settle(); } };
    el.onkeydown = e => {
      const w = {ArrowUp: .25, ArrowDown: -.25}[e.key], y = {ArrowLeft: -.5, ArrowRight: .5}[e.key];
      if (w) change(wider(design, g, g.w, 1 + w / g.w)); else if (y && g.slides) change(along(design, g, y)); else return; e.preventDefault();
    };
  }
  want.forEach((w, k) => {
    const g = Object.assign(grips[k], w); g.tag.textContent = `${mm(2 * g.w)} wide`;
    g.el.setAttribute("aria-label", `${g.name}, ${mm(2 * g.w)} wide. Arrow keys up and down change the width${g.slides ? ", left and right move it" : ""}.`);
  });
}

const AXIS = new THREE.Vector3(1, 0, 0), side = new THREE.Vector3(), eye = new THREE.Vector3(), tmp = new THREE.Vector3(), ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), plane = new THREE.Plane();
/** The direction that points straight out of the barrel as you see it. */
function outward() { cam.getWorldDirection(eye); side.crossVectors(AXIS, eye).normalize(); if (side.dot(tmp.set(0, 1, 0).applyQuaternion(cam.quaternion)) < 0) side.negate(); return side; }
function point(e) { const r = renderer.domElement.getBoundingClientRect(); ndc.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(ndc, cam); }
/** Where the pointer is on the sheet through the barrel's middle: along it, and out from it. */
function aim(e) { const out = outward().clone(); plane.setFromNormalAndCoplanarPoint(tmp.crossVectors(AXIS, out), new THREE.Vector3()); point(e); const p = ray.ray.intersectPlane(plane, new THREE.Vector3()); return p && {along: p.x, out: p.dot(out)}; }
function pull(e, g) {
  const d = g.drag, now = aim(e); if (!now || !d.at) return;
  d.way ??= Math.hypot(e.clientX - d.x, e.clientY - d.y) < 5 ? null : !g.slides || Math.abs(now.out - d.at.out) >= Math.abs(now.along - d.at.along) ? "out" : "along"; if (!d.way) return;
  change(d.way === "out" ? wider(d.from, g, d.w, Math.max(.1, now.out / d.at.out)) : along(d.from, g, now.along - d.at.along), true);
}
function placeGrips() {
  const out = outward(), r = renderer.domElement, list = C.stack(design), gap = 1.1;
  for (const g of grips) {
    const y = g.y, near = list.filter(o => Math.abs(o.y - y) < .02), o = (g.side < 0 ? near[0] : near.at(-1)) || list.reduce((a, b) => Math.abs(b.y - y) < Math.abs(a.y - y) ? b : a);
    // the outline's reach in that direction; bench turns the elbow's (x, z) into the world's (-y, z)
    let reach = 0; o.r.forEach((v, k) => { const a = k * 2 * Math.PI / o.r.length + o.turn; reach = Math.max(reach, v * (-Math.cos(a) * out.y + Math.sin(a) * out.z)); });
    tmp.copy(out).multiplyScalar(reach + .4); tmp.x = y + (g.i > 0 && g.i < design.bands.length && g.side && design.bands[g.i - 1].join === "step" ? g.side * gap : 0); tmp.project(cam);
    g.el.style.transform = `translate(${((tmp.x + 1) / 2 * r.clientWidth).toFixed(1)}px,${((1 - tmp.y) / 2 * r.clientHeight).toFixed(1)}px)`;
  }
}

// ---------------------------------------------------------------- the cannon itself is clickable

let down = null;
renderer.domElement.addEventListener("pointerdown", e => { down = [e.clientX, e.clientY]; });
const hit = e => { point(e); const h = ray.intersectObject(barrel, true)[0]; return h ? barrel.worldToLocal(h.point.clone()).y : null; };
const bandAt = y => { const ys = C.rings(design); let i = 0; while (i < design.bands.length - 1 && y > ys[i + 1]) i++; return [i, (y - ys[i]) / design.bands[i].len]; };
renderer.domElement.addEventListener("click", e => { if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return; const y = hit(e); chosen = y === null ? -1 : bandAt(y)[0]; sync(); });
renderer.domElement.addEventListener("dblclick", e => { const y = hit(e); if (y === null) return; const [i, u] = bandAt(y); change(C.split(design, i, u)); });

// ---------------------------------------------------------------- keeping it

const say = t => { $("msg").textContent = t; };
let downloads = null; const hosted = !!window.claude?.use;
const savers = show => { $("save").hidden = !show; };
if (hosted) { savers(false); window.claude.use("downloads").then(d => { downloads = d; savers(!!d); }).catch(() => {}); }
const HOW = "Print each piece standing as it opens, with supports off. Slide the sleeve up the forearm from the wrist, then push the muzzle's post into the wrist and twist a quarter turn to lock.";
/** One STL per piece, each at printed size and standing the way it prints. */
async function save() {
  settle(); if (stale) rebuild();
  for (const p of current) {
    const problem = C.checkContact(p);
    if (problem) { say(problem); return; }
  }
  const files = current.map(p => ({filename: `cannon-${p.name}.stl`, data: new Blob([C.stl(p.solid.getMesh())])}));
  try {
    for (const f of files) {
      if (hosted) await downloads.save(f);
      else { const a = Object.assign(document.createElement("a"), {href: URL.createObjectURL(f.data), download: f.filename}); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); await new Promise(r => setTimeout(r, 150)); }
    }
    say(`Saved ${files.length} files: ${files.map(f => f.filename).join(", ")}. ${HOW}`);
  } catch (e) { say(e.code === "declined" ? "Not saved." : "This app couldn't save the files. Open the page in a browser on a computer and try again."); }
}
$("save").onclick = save;
$("copy").onclick = async () => { const t = C.encode(design); try { await navigator.clipboard.writeText(t); say("Design code copied. Paste it below, on any computer, to get this cannon back."); } catch { $("code").value = t; $("code").select(); say("Copy the code from the box below."); } };
$("code").oninput = () => { const t = $("code").value.trim(); if (!t) return; try { chosen = -1; change(C.decode(t)); frame(); $("code").value = ""; say("Design opened."); } catch { say("That isn't a complete cannon code. It starts with cannon2:"); } };

// ---------------------------------------------------------------- go

function frame() { const L = C.length(design), mid = C.RIM - L / 2, span = L + ($("arm").checked ? 26 : 8); orbit.target.set(mid + ($("arm").checked ? 9 : 0), 0, 0); const d = Math.max(130, span / 2 / Math.tan(14 * rad) / Math.min(1.5, cam.aspect) * 1.2), v = cam.position.clone().sub(orbit.target); if (v.length() < 1) v.set(-.42, .4, 1); cam.position.copy(orbit.target).add(v.setLength(d)); orbit.update(); dirty = true; }
orbit.addEventListener("change", () => { dirty = true; });
new ResizeObserver(() => { const r = $("stage").getBoundingClientRect(); renderer.setPixelRatio(Math.min(2, devicePixelRatio)); renderer.setSize(r.width, r.height); cam.aspect = r.width / Math.max(1, r.height); cam.updateProjectionMatrix(); dirty = true; }).observe($("stage"));

async function start(saved) {
  theme();
  try { $("color").value = localStorage.getItem(KEY + "-color") || $("color").value; } catch {}
  paint($("color").value);
  try { design = C.decode(saved?.design || recall() || ""); } catch {}
  wasm = await Module(); wasm.setup();
  const solid = k => new wasm.Manifold(new wasm.Mesh(raw(FORGE[k])));
  fixed = {cutter: solid("cutter"), ribs: solid("ribs"), post: solid("post")};
  for (const [k, m, inArm] of [["bone", bone, false], ["arm", bone, true], ["pad", bone, true]]) {
    const s = solid(k), mesh = new THREE.Mesh(geometry(s), m); s.delete(); mesh.castShadow = mesh.receiveShadow = true;
    if (inArm) { mesh.position.y = FORGE.upperArm; const turn = new THREE.Group(); turn.rotation.y = Math.PI / 2; turn.add(mesh); arm.add(turn); } else bench.add(mesh);
  }
  const r = $("stage").getBoundingClientRect(); cam.aspect = r.width / Math.max(1, r.height); cam.position.set(-70, 66, 165); frame(); sync();
  renderer.setAnimationLoop(() => { if (stale) rebuild(); orbit.update(); if (dirty) { dirty = false; renderer.render(scene, cam); placeGrips(); } });
}
window.claude?.hot?.snapshot?.(() => ({design: C.encode(design)}));
const boot = s => start(s).catch(e => { console.error(e); $("stats").textContent = "The shape engine didn't load. Check your connection and reload the page."; });
window.claude?.hot?.ready ? window.claude.hot.ready(boot) : boot(window.claude?.hot?.data);
