// The arm cannon as a stack of bands. Pure geometry: no page, no three.js, so the tests can run it too.
//
// Coordinates are the elbow's: y = 0 at the elbow ball, the barrel runs toward -y, and the rim is at y = RIM.
// What comes out is a ring arm, as in armature/rings.py: the forearm bone is the core. The shape above the wrist is a sleeve
// that slides up the bone from the wrist, in one piece or cut at its joints; the shape below the wrist is the muzzle,
// whose post goes into the wrist and locks with a quarter turn. Every piece prints with +y up.
// Sizes are design units; a print is S times that.
//
// A design is {bands: [...], bore, depth, cut}, muzzle first. A band is
//   len            length in mm
//   w0, w1         half width at its muzzle end and its elbow end
//   boxy           0 round .. 1 square
//   sides          0 for smooth, or the number of flat sides
//   twist          degrees per 10 mm
//   stagger        turn the far end half a side, which makes triangular gem facets
//   join           how it meets the next band: "flow", "crisp" or "step" (a step may have two widths)
// bore and depth are the muzzle opening's half width and how deep it goes before closing.
// cut says whether the sleeve comes apart at its crisp and step joints.

const F = globalThis.FORGE.dims;                                 // fixed by the bone; written by armature/build.py from rings.py
export const {S, RIM, WRIST, STACK_END, SKIRT, STOP} = F;
export const WALL = 1.4, MAX_W = 18, MIN_LEN = 1, SHORTEST = 50, LONGEST = 85, MIN_PIECE = 3;
const BORE_END = WRIST - WALL;                                   // the point of the bore's roof stops a wall short of the wrist
export const SIDES = [0, 4, 5, 6, 8, 10, 12, 24];
const N = 240, STEP = 2 * Math.PI / N;       // points round a ring; every entry in SIDES puts its corners on one
const SLOPE = 1;                             // steepest overhang: 45 degrees
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), round = (v, d = 2) => +v.toFixed(d);

// ---------------------------------------------------------------- cross-sections

const shapes = new Map();

/** Outline with half width 1: radius at each of the N angles, and for flat-sided ones the direction and distance of each side. */
export function shape(sides, boxy, stagger = 0) {
  const key = `${sides}|${boxy.toFixed(3)}|${stagger}`;
  if (shapes.has(key)) return shapes.get(key);
  const p = 2 * 7 ** boxy, at = a => (Math.abs(Math.cos(a)) ** p + Math.abs(Math.sin(a)) ** p) ** (-1 / p);
  let out;
  if (!sides) out = {r: Array.from({length: N}, (_, k) => at(k * STEP))};
  else {
    let v = Array.from({length: sides}, (_, i) => { const a = (i + .5) * 2 * Math.PI / sides; return [at(a) * Math.cos(a), at(a) * Math.sin(a)]; });
    const big = Math.max(...v.flat().map(Math.abs)); v = v.map(([x, y]) => [x / big, y / big]);
    const turn = stagger * Math.PI / sides;
    const faces = v.map((a, i) => { const b = v[(i + 1) % sides], t = Math.atan2(a[0] - b[0], b[1] - a[1]); return [t + turn, a[0] * Math.cos(t) + a[1] * Math.sin(t)]; });
    const c = Math.cos(turn), s = Math.sin(turn);
    out = {faces, corners: v.map(([x, y]) => [x * c - y * s, x * s + y * c]), r: radii(faces)};
  }
  out.min = Math.min(...out.r); out.max = Math.max(...out.r);
  if (shapes.size > 400) shapes.clear();
  shapes.set(key, out); return out;
}

/** Radius at each angle of the convex outline bounded by [direction, distance] sides. */
function radii(faces) {
  return Array.from({length: N}, (_, k) => {
    let r = Infinity;
    for (const [t, h] of faces) { const c = Math.cos(k * STEP - t); if (c > 1e-6) r = Math.min(r, h / c); }
    return r;
  });
}

// ---------------------------------------------------------------- tidying a design

export const length = d => d.bands.reduce((s, b) => s + b.len, 0);
/** y of each ring, muzzle first: one more than there are bands. */
export const rings = d => { const ys = [RIM - length(d)]; for (const b of d.bands) ys.push(ys.at(-1) + b.len); return ys; };

/** Least radius: round the elbow's bowl, round the bone, and for a muzzle that carries the post. */
const need = y => y >= STOP - WALL ? F.BOWL + WALL : y >= WRIST - 1e-6 ? F.HOLE + WALL : 4;

/** A copy with every value in range: never too thin for the bone, too steep to print or too short to have a muzzle. */
export function clean(design) {
  const d = structuredClone(design);
  d.cut = d.cut !== false;
  d.bands = d.bands.slice(0, 40).map((b, i, all) => ({
    len: clamp(+b.len || MIN_LEN, MIN_LEN, LONGEST), w0: +b.w0 || 11, w1: +b.w1 || 11, boxy: clamp(+b.boxy || 0, 0, 1),
    sides: SIDES.includes(+b.sides) ? +b.sides : 0, twist: +b.twist || 0, stagger: !!b.stagger && !!+b.sides,
    join: i === all.length - 1 || !["crisp", "step"].includes(b.join) ? "flow" : b.join}));
  let L = length(d);
  if (L < SHORTEST) d.bands[0].len += SHORTEST - L;
  if (L > LONGEST) { const k = (L - LONGEST) / L; for (const b of d.bands) b.len = Math.max(MIN_LEN, b.len * (1 - k)); }
  const ys = rings(d);
  d.bands.forEach((b, i) => {
    const s = shape(b.sides, b.boxy), fit = (w, y) => clamp(w, need(y) / s.min, MAX_W);
    b.w0 = fit(b.w0, ys[i]); b.w1 = fit(b.w1, ys[i + 1]);
    const past = d.bands[i - 1];
    if (past && past.join !== "step") past.w1 = b.w0 = fit(Math.max(b.w0, need(ys[i]) / shape(past.sides, past.boxy).min), ys[i]);
  });
  for (const b of d.bands) {
    const most = 450 / Math.max(b.w0, b.w1);                     // beyond this a corner leans out past 45 degrees
    b.twist = b.stagger ? 0 : clamp(b.twist, -most, most);
    for (const k of ["len", "w0", "w1", "boxy", "twist"]) b[k] = round(b[k], k === "boxy" ? 3 : 2);
  }
  const first = shape(d.bands[0].sides, d.bands[0].boxy);
  d.bore = round(clamp(+d.bore || 0, 0, d.bands[0].w0 - WALL / first.min));
  if (d.bore < 1.5) d.bore = 0;
  d.depth = round(clamp(+d.depth || 0, 1, Math.max(1, BORE_END - ys[0] - d.bore * first.max)));
  if (d.bore) d.bore = round(Math.min(d.bore, (BORE_END - ys[0] - 1) / first.max));
  return d;
}

/** Where the sleeve comes apart: up to two crisp or step joints, steps first, then nearest the wrist. The elbow piece always reaches SKIRT. */
export function cuts(d) {
  if (!d.cut) return [];
  const ys = rings(d), out = [];
  const joints = d.bands.slice(0, -1).map((b, i) => ({y: ys[i + 1], step: b.join === "step", ok: b.join !== "flow"})).filter(j => j.ok && j.y >= STACK_END + MIN_PIECE && j.y <= SKIRT);
  for (const j of joints.sort((a, b) => b.step - a.step || a.y - b.y)) if (out.length < 2 && out.every(y => Math.abs(y - j.y) >= MIN_PIECE)) out.push(j.y);
  return out.sort((a, b) => a - b);
}

/** The pieces, muzzle first: {name, y0, y1}. The muzzle ends at WRIST and the sleeve starts at STACK_END, whatever the bands do. */
export function spans(d) {
  const at = [STACK_END, ...cuts(d), RIM], n = at.length - 2;
  return [{name: "muzzle", y0: RIM - length(d), y1: WRIST}, ...at.slice(0, -1).map((y, i) => ({name: i === n ? "elbow" : n > 1 ? `ring-${n - i}` : "ring", y0: y, y1: at[i + 1]}))];
}

// ---------------------------------------------------------------- the stack of rings

/** Never-overshooting smooth curve through points. */
function curve(t, v) {
  const n = t.length, h = [], s = [], m = Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) { h.push(t[i + 1] - t[i]); s.push((v[i + 1] - v[i]) / h[i]); }
  for (let i = 1; i < n - 1; i++) if (s[i - 1] * s[i] > 0) { const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / s[i - 1] + b / s[i]); }
  m[0] = s[0]; m[n - 1] = s[n - 2];
  return x => {
    let i = 0; while (i < n - 2 && x > t[i + 1]) i++;
    const u = (x - t[i]) / h[i], w = 1 - u;
    return (1 + 2 * u) * w * w * v[i] + u * w * w * h[i] * m[i] + u * u * (3 - 2 * u) * v[i + 1] - u * u * w * h[i] * m[i + 1];
  };
}

const ease = u => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };

/** Half width along the barrel: y => width, one function per band. */
export function widths(d) {
  const ys = rings(d), out = [];
  for (let i = 0; i < d.bands.length;) {
    let j = i; while (j < d.bands.length - 1 && d.bands[j].join === "flow") j++;
    const f = curve(ys.slice(i, j + 2), [d.bands[i].w0, ...d.bands.slice(i, j + 1).map(b => b.w1)]);
    for (; i <= j; i++) out.push(f);
  }
  return out;
}

const between = (p, q, y) => { const u = (y - p.y) / (q.y - p.y); return {y, turn: p.turn + (q.turn - p.turn) * u, r: p.r.map((v, a) => v + (q.r[a] - v) * u)}; };

/** Every ring of the outside, from the muzzle up: {y, turn, r: radius at N angles}. Its .gems are bands to fill in with exact flat facets. */
const stacks = new WeakMap();
export function stack(d) { if (!stacks.has(d)) stacks.set(d, pile(d)); return stacks.get(d); }

function pile(d) {
  const ys = rings(d), width = widths(d), out = [], gems = [];
  let turn = 0, stagger = 0;
  d.bands.forEach((b, i) => {
    const own = shape(b.sides, b.boxy, stagger), next = d.bands[i + 1], past = d.bands[i - 1];
    const flowsUp = next && b.join === "flow", flowsDown = past && past.join === "flow";
    const far = b.stagger ? shape(b.sides, b.boxy, stagger + 1) : null;
    const near = past && shape(past.sides, past.boxy, past.sides === b.sides ? stagger : 0), above = next && shape(next.sides, next.boxy, next.sides === b.sides ? stagger : 0);
    // gem facets run slantwise between the sampled angles, so they are made whole; the rings sit just inside and carry any slope
    const gem = far && Math.max(...far.r.map((v, a) => v * b.w1 - own.r[a] * b.w0)) <= b.len * SLOPE;
    if (gem) { const at = (s, w, y) => s.corners.map(([p, q]) => { const c = Math.cos(turn), z = Math.sin(turn); return [w * (p * c - q * z), y, w * (p * z + q * c)]; }); gems.push([...at(own, b.w0, ys[i]), ...at(far, b.w1, ys[i + 1])]); }
    const n = Math.max(1, Math.ceil(b.len / .8));
    for (let k = 0; k <= n; k++) {
      const u = k / n, y = ys[i] + u * b.len;
      let r;
      if (far) r = radii([...own.faces.map(([t]) => [t, (1 - u) * b.w0 * reach(own, t) + u * b.w1 * reach(far, t)]), ...far.faces.map(([t]) => [t, (1 - u) * b.w0 * reach(own, t) + u * b.w1 * reach(far, t)])]).map(v => gem ? v - .15 : v);
      else {
        // where bands flow together, each is itself at its middle and halfway to its neighbour at the ring between them
        const w = width[i](y), mix = u < .5 ? (flowsDown ? .5 - .5 * ease(2 * u) : 0) : (flowsUp ? .5 * ease(2 * u - 1) : 0), other = u < .5 ? near : above;
        r = own.r.map((v, a) => w * (mix ? v + (other.r[a] - v) * mix : v));
      }
      out.push({y, turn: turn + b.twist * u * b.len / 10 * Math.PI / 180, r});
    }
    turn += b.twist * b.len / 10 * Math.PI / 180;
    if (b.stagger) stagger = (stagger + 1) % 2;
  });
  // pieces print apart, so each ends on a ring of its own and nothing has to carry what is across a cut
  for (const y of [WRIST, STACK_END]) if (!out.some(o => Math.abs(o.y - y) < 1e-6)) { const j = out.findIndex(o => o.y > y); out.splice(j, 0, between(out[j - 1], out[j], y)); }
  const gaps = [[WRIST, STACK_END], ...cuts(d).map(y => [y, y])], apart = (lo, hi) => gaps.some(([a, b]) => lo.y > a - 1e-6 && hi.y < b + 1e-6);
  // where a band juts out over the one below, make room for the slope that will carry it
  for (let i = out.length - 1; i > 0; i--) {
    if (out[i].y - out[i - 1].y > 1e-6 || apart(out[i - 1], out[i])) continue;
    const jut = Math.max(...out[i].r.map((v, a) => v - out[i - 1].r[a])), foot = out[i].y - jut / SLOPE;
    if (jut < .01) continue;
    for (let j = i - 1; j > 0; j--) if (out[j - 1].y < foot && out[j].y > foot + 1e-3) {
      out.splice(j, 0, between(out[j - 1], out[j], foot)); i++; break;
    }
  }
  const bore = d.bore && shape(d.bands[0].sides, d.bands[0].boxy), roof = ys[0] + d.depth;
  for (let i = out.length - 1; i >= 0; i--) {
    const o = out[i], up = out[i + 1], least = need(o.y);
    for (let a = 0; a < N; a++) {
      let v = Math.max(o.r[a], least);
      if (bore) { const b = d.bore * bore.r[a] - Math.max(0, o.y - roof); if (b > 0) v = Math.max(v, b + WALL); }
      if (up && !apart(o, up)) v = Math.max(v, up.r[a] - (up.y - o.y) * SLOPE);       // nothing may overhang by more than 45 degrees
      o.r[a] = v;
    }
  }
  // Each piece stands on its own first ring. Widen the outer surface
  // locally when the opening leaves too little material under the stack.
  // Do this after the slope pass: added material tapers inward as Z rises.
  const rule = globalThis.FORGE.contact;
  const area = r => r.reduce((sum, v, i) => sum + v * r[(i + 1) % N], 0) * Math.sin(STEP) / 2;
  for (const {name, y0, y1} of spans(d)) {
    const first = out.findLastIndex(o => o.y < y0 + 1e-6), last = out.findIndex(o => o.y > y1 - 1e-6);
    const rows = out.slice(first, last + 1), muzzle = name === "muzzle";
    const hole = muzzle ? (bore ? area(bore.r) * d.bore ** 2 : 0) : rule.hole;
    const peak = Math.max(...rows.map(o => area(o.r))) - (muzzle ? 0 : hole);
    const height = (y1 - y0 + (muzzle ? rule.post : 0)) * S;
    const target = requiredArea(peak * S * S, height) / (S * S);
    const base = area(rows[0].r);
    if (base - hole >= target * 1.05) continue;
    const scale = Math.sqrt((hole + target * 1.12) / base);
    const foot = rows[0].r.map(v => v * scale);
    for (const o of rows) {
      const taper = Math.max(0, o.y - y0 - .8 / S);
      o.r = o.r.map((v, i) => Math.max(v, foot[i] - taper));
    }
  }
  const kept = out.filter((o, i) => !i || o.y - out[i - 1].y > 1e-6 || o.r.some((v, a) => Math.abs(v - out[i - 1].r[a]) > 1e-4));
  kept.gems = gems; return kept;
}

const reach = (s, t) => Math.max(...s.r.map((v, k) => v * Math.cos(k * STEP - t)));

// ---------------------------------------------------------------- solids

/** Drop rings that the ones around them already describe, to within a hundredth of a millimetre. */
function thin(list) {
  const out = [list[0]];
  for (let i = 0; i < list.length - 1;) {
    let j = i + 1;
    const fits = k => { const a = list[i], b = list[k], h = b.y - a.y; if (h < 1e-6) return false; for (let m = i + 1; m < k; m++) { const o = list[m], u = (o.y - a.y) / h; if (Math.abs(o.turn - a.turn - (b.turn - a.turn) * u) > 1e-6 || Math.abs(b.turn - a.turn) > .12) return false; for (let n = 0; n < N; n += 2) if (Math.abs(a.r[n] + (b.r[n] - a.r[n]) * u - o.r[n]) > .01) return false; } return true; };
    while (j + 1 < list.length && list[j + 1].y - list[i].y > 1e-6 && fits(j + 1)) j++;
    out.push(list[j]); i = j;
  }
  return out;
}

function tube(list) {
  const pos = new Float32Array((list.length * N + 2) * 3), tri = [];
  list.forEach((o, i) => o.r.forEach((r, k) => { const a = k * STEP + o.turn; pos.set([r * Math.cos(a), o.y, r * Math.sin(a)], (i * N + k) * 3); }));
  const lo = list.length * N, hi = lo + 1; pos.set([0, list[0].y, 0], lo * 3); pos.set([0, list.at(-1).y, 0], hi * 3);
  for (let k = 0; k < N; k++) {
    const q = (k + 1) % N, top = (list.length - 1) * N;
    tri.push(lo, k, q, hi, top + q, top + k);
    for (let i = 0; i < list.length - 1; i++) { const a = i * N + k, b = i * N + q; tri.push(a, a + N, b + N, a, b + N, b); }
  }
  return {numProp: 3, vertProperties: pos, triVerts: new Uint32Array(tri)};
}

function boreTube(d) {
  const s = shape(d.bands[0].sides, d.bands[0].boxy), y = RIM - length(d), tip = d.bore * s.max, at = k => s.r.map(v => Math.max(.02, d.bore * v * k));
  return tube([{y: y - 1, turn: 0, r: at(1)}, {y: y + d.depth, turn: 0, r: at(1)}, {y: y + d.depth + tip, turn: 0, r: at(0)}]);
}

/** The finished pieces, muzzle first: [{name, y0, y1, solid}], each solid a Manifold in the elbow's frame, for the caller to delete.
 *  fixed holds Manifolds from armature/build.py: cutter (the bone and the elbow's swing), ribs (at full length) and post (in place at the wrist). */
export function pieces({Manifold, Mesh}, fixed, design) {
  const d = clean(design), bin = [], keep = m => (bin.push(m), m), slab = (y0, y1) => keep(Manifold.cube([80, y1 - y0, 80]).translate([-40, y0, -40]));
  try {
    const list = stack(d), gems = list.gems.map(g => keep(Manifold.hull(g)));
    return spans(d).map(({name, y0, y1}) => {
      const from = list.findLastIndex(o => o.y < y0 + 1e-6), to = list.findIndex(o => o.y > y1 - 1e-6);
      let m = keep(new Manifold(new Mesh(tube(thin(list.slice(from, to + 1))))));
      if (gems.length) m = keep(keep(Manifold.union([m, ...gems])).intersect(slab(y0, y1)));
      if (name === "muzzle") {
        if (d.bore) m = keep(m.subtract(keep(new Manifold(new Mesh(boreTube(d))))));
        m = keep(m.add(fixed.post));
      } else {
        m = keep(m.subtract(fixed.cutter));
        if (y1 - y0 > 1.3) m = keep(m.add(keep(fixed.ribs.intersect(slab(y0 + .6, y1 - .6)))));     // as rings.ribs: clear of both ends
      }
      return {name, y0, y1, solid: m.simplify(0)};
    });
  } finally { for (const b of bin) b.delete(); }
}

function requiredArea(peak, h) {
  const rule = globalThis.FORGE.contact;
  return Math.max(peak * rule.fraction, h * rule.rate * Math.min(1, h / rule.ramp));
}

// Check the finished, cut solid when saving. Keep the interactive preview fast.
export function checkContact({name, solid}) {
  const bin = [], keep = m => (bin.push(m), m);
  try {
    const part = keep(solid.rotate([90, 0, 0])), bounds = part.boundingBox();
    const z = bounds.min[2], h = (bounds.max[2] - z) * S;
    const slice = t => keep(part.slice(z + t / S));
    let column = slice(.1);
    for (const depth of globalThis.FORGE.contact.depths) {
      if (depth < h && depth !== .1) column = keep(column.intersect(slice(depth)));
    }
    const count = Math.max(1, Math.ceil((h - .301) / .5));
    let peak = 0;
    for (let i = 0; i <= count; i++) peak = Math.max(peak, slice(.3 + (h - .301) * i / count).area());
    const attached = column.area() * S * S, need = requiredArea(peak * S * S, h);
    if (attached < need) return `Widen the first band of the ${name}. Bed contact is ${attached.toFixed(1)} mm² and needs ${need.toFixed(1)} mm².`;
  } finally { for (const m of bin) m.delete(); }
}

/** STL bytes at printed size, standing as it prints: +y up, lowest point on the bed. */
export function stl(mesh) {
  const {vertProperties: v, triVerts: t, numProp: p} = mesh, n = t.length / 3, out = new DataView(new ArrayBuffer(84 + n * 50));
  let low = Infinity; for (let i = 1; i < v.length; i += p) low = Math.min(low, v[i]);
  out.setUint32(80, n, true);
  for (let i = 0; i < n; i++) {
    const c = [0, 1, 2].map(k => { const j = t[i * 3 + k] * p; return [S * v[j], -S * v[j + 2], S * (v[j + 1] - low)]; });
    const [a, b] = [1, 2].map(k => c[k].map((x, m) => x - c[0][m])), nrm = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], l = Math.hypot(...nrm) || 1;
    [...nrm.map(x => x / l), ...c.flat()].forEach((x, k) => out.setFloat32(84 + i * 50 + k * 4, x, true));
  }
  return new Uint8Array(out.buffer);
}

/** Smallest angle the arm must be held out for the barrel to miss the armored hip. */
export function clearAt(d) {
  const pts = stack(d).map(o => [-o.y, Math.max(...o.r)]);
  for (let a = 0; a <= 60; a++) {
    const s = Math.sin(a * Math.PI / 180), c = Math.cos(a * Math.PI / 180);
    if (pts.every(([along, r]) => { const y = 44 - (36 + along) * c; return y > 7 || y < -75 || 26 + (36 + along) * s - r * c > 25; })) return a;
  }
  return 60;
}

// ---------------------------------------------------------------- shaping the whole cannon

/** Half width at any y. */
export function widthAt(d, y) {
  const ys = rings(d); let i = 0; while (i < d.bands.length - 1 && y > ys[i + 1]) i++;
  const b = d.bands[i]; return b.stagger ? b.w0 + (b.w1 - b.w0) * (y - ys[i]) / b.len : widths(d)[i](y);
}

/** Scale the width by k at the muzzle (at 0), the middle (.5) or the elbow end (1), fading out toward the other two. Every band keeps its character. */
export function swell(design, at, k) {
  const d = structuredClone(at === .5 && design.bands.length < 2 ? split(design, 0) : design), L = length(d), ys = rings(d), mid = ys[0] + L / 2;
  const pull = u => at === 0 ? 1 - ease(2 * u) : at === 1 ? ease(2 * u - 1) : u < .5 ? ease(2 * u) : 1 - ease(2 * u - 1);
  const scaled = k => { const e = structuredClone(d); e.bands.forEach((b, i) => { b.w0 *= 1 + (k - 1) * pull((ys[i] - ys[0]) / L); b.w1 *= 1 + (k - 1) * pull((ys[i + 1] - ys[0]) / L); }); return e; };
  // the middle may fall between rings, so pull them hard enough that the middle itself goes where it was asked
  const share = at === .5 ? clamp((widthAt(scaled(1.1), mid) / widthAt(d, mid) - 1) / .1, .3, 1) : 1;
  return clean(scaled(Math.max(.1, 1 + (k - 1) / share)));
}

/** Stretch or squash the whole cannon to a length. */
export function stretch(design, to) {
  const d = structuredClone(design), k = clamp(to, SHORTEST, LONGEST) / length(d);
  for (const b of d.bands) b.len *= k;
  return clean(d);
}

/** Cover the same silhouette with n even rows of gem facets. */
export function facet(design, n) {
  const L = length(design), lo = RIM - L, main = design.bands.reduce((a, b) => b.len > a.len ? b : a), w = Array.from({length: n + 1}, (_, i) => widthAt(design, lo + L * i / n));
  return clean({...design, bands: Array.from({length: n}, (_, i) => ({len: L / n, w0: w[i], w1: w[i + 1], boxy: main.boxy, sides: main.sides || 8, twist: 0, stagger: true, join: "crisp"}))});
}

// ---------------------------------------------------------------- editing one band

/** Cut band i at fraction u of its length. The shape doesn't change until something is dragged. */
export function split(design, i, u = .5) {
  const d = structuredClone(design), b = d.bands[i], w = widthAt(d, rings(d)[i] + b.len * u);
  if (b.len < 2 * MIN_LEN || d.bands.length >= 40) return design;
  u = clamp(u, MIN_LEN / b.len, 1 - MIN_LEN / b.len);
  const inFlow = b.join === "flow" && i < d.bands.length - 1 || d.bands[i - 1]?.join === "flow";
  d.bands.splice(i, 1, {...b, len: b.len * u, w1: w, join: inFlow ? "flow" : "crisp"}, {...b, len: b.len * (1 - u), w0: w});
  return clean(d);
}

/** Take band i out; a neighbour stretches to fill its place. */
export function remove(design, i) {
  if (design.bands.length < 2) return design;
  const d = structuredClone(design), [b] = d.bands.splice(i, 1), j = Math.min(i, d.bands.length - 1), n = d.bands[j];
  n.len += b.len; if (j === i) n.w0 = b.w0; else n.w1 = b.w1;
  return clean(d);
}

/** Move ring i to y, taking length from one neighbour and giving it to the other. Ring 0 is the muzzle, which sets the length. */
export function slide(design, i, y) {
  const d = structuredClone(design), ys = rings(d), B = d.bands;
  if (i === 0) { const rest = length(d) - B[0].len; B[0].len = clamp(ys[1] - y, Math.max(MIN_LEN, SHORTEST - rest), LONGEST - rest); }
  else if (i < B.length) { const at = clamp(y, ys[i - 1] + MIN_LEN, ys[i + 1] - MIN_LEN); B[i - 1].len = at - ys[i - 1]; B[i].len = ys[i + 1] - at; }
  return clean(d);
}

/** Set ring i's half width. side picks one lip of a step: -1 toward the muzzle, 1 toward the elbow. */
export function widen(design, i, w, side = 0) {
  const d = structuredClone(design), below = d.bands[i - 1], above = d.bands[i];
  if (below && (side <= 0 || below.join !== "step")) below.w1 = w;
  if (above && (side >= 0 || below?.join !== "step")) above.w0 = w;
  return clean(d);
}

// ---------------------------------------------------------------- starting points

const band = (len, w0, w1 = w0, more = {}) => ({len, w0, w1, boxy: 0, sides: 0, twist: 0, stagger: false, join: "crisp", ...more});
const flow = {join: "flow"}, box = {boxy: 1}, gem = {sides: 8, stagger: true}, spin = {sides: 6, twist: 26};

export const PRESETS = {
  sleek: {label: "Envelope", bore: 6.6, depth: 10.5, bands: [band(7, 9.4, 10.8, flow), band(11, 10.8, 12.4, flow), band(16, 12.4, 12.8, flow), band(14, 12.8, 12.3, flow), band(13, 12.3, 11.2, flow)]},
  hero: {label: "Hero", bore: 8, depth: 9.1, bands: [band(2, 12.6, 14.2), band(6, 14.2), band(3, 14.2, 11.4), band(2.8, 11.4), band(2.2, 11.4, 13.6), band(10, 13.6), band(15, 13.6, 13), band(2, 13, 11.4), band(1.6, 11.4), band(1.4, 11.4, 12.2), band(15, 12.2, 11)]},
  // the ring arm in armature/rings.py: muzzle block and its neck, front block, stripe, elbow block
  brick: {label: "Brick", bore: 6.4, depth: 7.5, bands: [band(17, 12.4, 12.4, {...box, join: "step"}), band(3, 10.6, 10.6, {...box, join: "step"}), band(10.5, 13, 13, {...box, join: "step"}), band(3, 11.2, 11.2, {boxy: .8, join: "step"}), band(29, 12.4, 12.4, {boxy: .9})]},
  gem: {label: "Gem", bore: 6, depth: 9, bands: [band(8, 9, 12.5, gem), band(8, 12.5, 14, gem), band(10, 14, 14.6, gem), band(10, 14.6, 13.6, gem), band(10, 13.6, 12.8, gem), band(15, 12.8, 12.4, {sides: 8})]},
  drill: {label: "Drill", bore: 3, depth: 3, bands: [band(19.5, 5, 11.4, spin), band(16.5, 11.4, 14, {...spin, join: "step"}), band(4, 12, 12, {join: "step"}), band(22, 13, 12)]},
};

/** A cannon nobody asked for. rand is a function like Math.random. */
export function surprise(rand = Math.random) {
  const pick = a => a[Math.floor(rand() * a.length)], between = (a, b) => a + (b - a) * rand();
  const n = 3 + Math.floor(rand() * 6), total = between(50, 74), parts = Array.from({length: n}, () => between(.4, 1.6)), sum = parts.reduce((a, b) => a + b);
  const base = {sides: pick(SIDES), boxy: pick([0, 0, .35, .7, 1])}, mood = rand(), bands = [];
  let w = between(8, 14);
  for (const p of parts) {
    const own = rand() < .3 ? {sides: pick(SIDES), boxy: pick([0, .5, 1])} : base, w1 = clamp(w + between(-3.5, 3.5), 7, 17);
    const join = mood < .35 ? "flow" : mood < .65 ? "crisp" : pick(["crisp", "step", "step"]);
    bands.push(band(p / sum * total, w, w1, {...own, join, stagger: own.sides > 0 && rand() < .3, twist: rand() < .2 ? between(-30, 30) : 0}));
    w = join === "step" ? clamp(w1 + between(-3, 3), 7, 17) : w1;
  }
  return clean({bands, bore: between(3, 8), depth: between(4, 16)});
}

/** Designs travel as short text. cannon1 codes, from before the sleeve could be cut, still open. */
export const encode = d => "cannon2:" + btoa(JSON.stringify([d.bore, d.depth, +d.cut, ...d.bands.map(b => [b.len, b.w0, b.w1, b.boxy, b.sides, b.twist, +b.stagger, "fcs".indexOf(b.join[0])])])).replace(/=+$/, "");
export function decode(text) {
  const m = /cannon([12]):([A-Za-z0-9+/]+)/.exec(text); if (!m) throw new Error("not a cannon code");
  const all = JSON.parse(atob(m[2])), [bore, depth] = all, cut = m[1] === "1" || !!all[2], rows = all.slice(m[1] === "1" ? 2 : 3); if (!rows.length) throw new Error("no bands");
  return clean({bore, depth, cut, bands: rows.map(([len, w0, w1, boxy, sides, twist, stagger, j]) => ({len, w0, w1, boxy, sides, twist, stagger: !!stagger, join: ["flow", "crisp", "step"][j]}))});
}
