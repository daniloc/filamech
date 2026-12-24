import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {toCreasedNormals} from 'three/addons/utils/BufferGeometryUtils.js';

const data = window.ARMATURE, M = data.dims, rad = Math.PI / 180;
const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer;
export function geometry(p,gem=false) {
  const g = new T.BufferGeometry();
  const points = Float32Array.from(new Int16Array(bytes(p.v)), x => x / 400);
  g.setAttribute('position', new T.BufferAttribute(points, 3));
  g.setIndex(new T.BufferAttribute(new Uint16Array(bytes(p.f)), 1));
  return toCreasedNormals(g, gem ? .05 : .45);
}

// A standing fixture. Reflect the entire left limb so the shoulder and thigh
// each keep their outward (+z) face, even on the opposite side.
export function studio(host, pick) {
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(26, 1, 1, 3000);
  const renderer = new T.WebGLRenderer({alpha:true, antialias:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  host.append(renderer.domElement);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.minDistance = 75;
  controls.maxDistance = 1600;
  controls.maxPolarAngle = Math.PI * .95;
  let dirty = true, angle = '3/4', focus = null, spread = false, right = false;
  controls.addEventListener('change', () => {dirty = true;});
  const key = new T.DirectionalLight(0xfff6ea, 2.4);
  key.position.set(-290, 195, 155);
  key.castShadow = true;
  key.shadow.mapSize.set(2048,2048);
  Object.assign(key.shadow.camera, {left:-180,right:180,bottom:-180,top:180,near:1,far:700});
  key.shadow.normalBias = .32;
  const rim = new T.DirectionalLight(0xe0eeff, 2.2);
  rim.position.set(150,90,-150);
  scene.add(key, rim, new T.HemisphereLight(0xffffff,0xc3ccd4,1.34));
  const plane = new T.Mesh(new T.PlaneGeometry(1600,1600), new T.ShadowMaterial({opacity:.17}));
  plane.rotation.x = -Math.PI/2;
  plane.position.y = -2*M.LEG*Math.cos(6*rad)-20;
  plane.receiveShadow = true;
  scene.add(plane);

  // Independent orthographic camera so inspecting a part never moves the figure.
  const detail = new T.Scene(), ortho = new T.OrthographicCamera(-1,1,1,-1,1,300);
  const light = new T.DirectionalLight(0xfff6ea,2);
  light.position.set(-2,1.5,1.6);
  ortho.add(light);
  detail.add(ortho,new T.HemisphereLight(0xffffff,0xc3ccd4,1.55));
  const sample=new T.Group();
  detail.add(sample);
  const orbit = new OrbitControls(ortho,renderer.domElement);
  orbit.enabled=false;
  orbit.minZoom=.5;
  orbit.maxZoom=6;
  orbit.rotateSpeed=.65;
  let editing = null;
  function reflectedDetail() {
    return editing.id.startsWith('foot') ? editing.id.endsWith('L') : editing.id.endsWith('R');
  }
  function projectHandles() {
    if(!editing) return;
    ortho.updateMatrixWorld();
    const w=host.clientWidth, h=host.clientHeight;
    // Map a design-space point to CSS pixels in the same camera as the mesh.
    editing.place((x,y,z)=>{
      const p=new T.Vector3(reflectedDetail()?-x:x,y,z).project(ortho);
      return [(1+p.x)*w/2,(1-p.y)*h/2];
    });
    dirty=true;
  }
  orbit.addEventListener('change', projectHandles);
  function detailView(snap=false) {
    const {size,center,axes}=editing.config;
    const w=host.clientWidth, h=host.clientHeight, px=Math.min(w/(size*.9),h/size);
    // Boots are modeled toe along +X. Inspect them standing on their soles.
    const basis=axes.map(i=>new T.Vector3().setComponent(i,1));
    // Reflect in the editor's width axis, after remapping boot coordinates.
    sample.scale.set(1,1,1);
    sample.scale.setComponent(axes[0],reflectedDetail()?-1:1);
    if(editing.config.dial) sample.rotation.set(0,-Math.PI/2,0);
    else sample.setRotationFromMatrix(new T.Matrix4().makeBasis(...basis).transpose());
    Object.assign(ortho,{left:-w/2/px,right:w/2/px,top:h/2/px,bottom:-h/2/px});
    if(snap) {
      const dim=editing.axis;
      if(editing.config.dial) orbit.target.set(-1,-7,5);
      else orbit.target.set(...center);
      if(reflectedDetail()) orbit.target.x*=-1;
      ortho.zoom=1;
      ortho.position.setFromSphericalCoords(100,Math.PI/2-(dim===2 ? .36 : 0),
        [0,-Math.PI/2,.64][dim]+(editing.id==='chest_back'||editing.plate===1?Math.PI:0)).add(orbit.target);
      orbit.update();
    }
    ortho.updateProjectionMatrix();
    projectHandles();
  }
  const paints = Array.from({length:5}, () => new T.MeshStandardMaterial({roughness:.54}));
  const groups = {}, anchors = {};
  function group(parent,x=0,y=0,z=0) {
    const g = new T.Group();
    g.position.set(x,y,z);
    parent.add(g);
    return g;
  }
  function slot(id, parent, x=0,y=0,z=0) {
    const g = group(parent,x,y,z);
    groups[id] = g;
    return g;
  }
  function mesh(parent, g, material, id) {
    const m = new T.Mesh(g, material);
    m.castShadow = m.receiveShadow = true;
    m.userData.slot = id;
    parent.add(m);
    return m;
  }
  const bones = Object.fromEntries(Object.entries(data.bones).map(([k,p]) => [k,geometry(p)]));
  function bone(parent,k,id=k) {return mesh(parent,bones[k],paints[3],id);}
  bone(scene,'pelvis');
  slot('pelvis',scene);
  const chest = group(scene,0,M.WAIST_Y,M.POST_Z-M.BORE_Z);
  bone(chest,'chest');
  mesh(chest,geometry(data.extras.reactor),paints[2],'chest');
  slot('chest',chest);
  slot('chest_back',chest);
  slot('head',chest,0,M.NECK_Y);
  const fist = geometry(data.ends.hand.fist.pieces[0]);
  for (const i of ['L','R']) {
    const half = group(scene);
    if (i === 'R') half.scale.x = -1;
    const arm = group(half,M.SHOULDER_X,M.SHOULDER_Y+M.WAIST_Y,M.POST_Z-M.BORE_Z);
    arm.rotation.z = 15*rad;
    bone(arm,'upper_arm','upper_arm'+i).rotation.y = Math.PI/2;
    slot('upper_arm'+i,arm).rotation.y = Math.PI/2;
    const fore = group(arm,0,-M.UPPER_ARM);
    fore.rotation.x = -16*rad;
    bone(fore,'forearm','forearm'+i);
    slot('forearm'+i,fore);
    const wrist = group(fore,0,-M.FOREARM);
    wrist.rotation.y = Math.PI/2;
    mesh(wrist,fist,paints[3],'forearm'+i).scale.x = -1;
    const leg = group(half,M.HIP_X);
    leg.rotation.z = 6*rad;
    bone(leg,'thigh','thigh'+i).rotation.y = Math.PI/2;
    slot('thigh'+i,leg);
    const shin = group(leg,0,-M.LEG);
    bone(shin,'shin','shin'+i);
    slot('shin'+i,shin);
    const ankle = group(shin,0,-M.LEG);
    ankle.rotation.z = -6*rad;
    ankle.rotation.y = 9*rad;
    const boot = slot('foot'+i,ankle);
    boot.rotation.y = -Math.PI/2;
    boot.scale.z = -1; // boots are drawn for the right leg, on their inner face
    anchors[i] = wrist;
  }
  function position() {
    for(const [slot,g] of Object.entries(groups)) for(const m of g.children) {
      const v = slot.startsWith('foot') ? [0,-1,0] : m.userData.d;
      m.position.fromArray(v).multiplyScalar(spread ? 25 : 0);
      if (spread && slot==='head') m.position.y += 17;
    }
    for (const wrist of Object.values(anchors)) wrist.position.y = -M.FOREARM - (spread ? 42 : 0);
    dirty = true;
  }
  function fit() {
    const center = new T.Vector3(0,-16,0);
    let size = host.clientHeight<710 ? 270 : 259;
    if (focus) {
      const box = new T.Box3().setFromObject(groups[focus]);
      if (!box.isEmpty()) {
        box.getCenter(center);
        size = Math.max(75,box.getSize(new T.Vector3()).length()*1.24);
      }
    } else if (spread) size = 315;
    const h = {Front:0,'3/4':26,Side:right?-90:90,Back:180}[angle]*rad;
    const dist = size / (.45 * Math.min(1,camera.aspect*(focus||spread?1.05:1.44)));
    controls.target.copy(center);
    camera.position.set(Math.sin(h),.11,Math.cos(h)).multiplyScalar(dist).add(center);
    controls.update();
    dirty = true;
  }
  new ResizeObserver(() => {
    renderer.setSize(host.clientWidth, host.clientHeight);
    camera.aspect = host.clientWidth / Math.max(1,host.clientHeight);
    camera.updateProjectionMatrix();
    if(editing) detailView(); else fit();
  }).observe(host);
  // Only a press on the visible insert grabs it. The rest of the
  // viewport keeps orbit controls, including Shift-drag over the lens.
  let lensDrag;
  host.addEventListener('pointerdown',e=>{
    if(!editing?.dragLens || e.button || !e.isPrimary || e.shiftKey || e.ctrlKey || e.metaKey) return;
    const rect=host.getBoundingClientRect(), ray=new T.Raycaster();
    ray.setFromCamera({x:2*(e.clientX-rect.left)/rect.width-1,y:1-2*(e.clientY-rect.top)/rect.height},ortho);
    if(ray.intersectObjects(sample.children)[0]?.object!==sample.children[1] || !sample.children[1]) return;
    const rise=new T.Vector3(0,1,0).project(ortho).sub(new T.Vector3().project(ortho)).y*rect.height/2;
    if(rise<1) return;
    e.stopPropagation();
    host.setPointerCapture(e.pointerId);
    host.style.cursor='ns-resize';
    lensDrag={pointer:e.pointerId,y:e.clientY,rise,move:editing.dragLens()};
  },true);
  host.addEventListener('pointermove',e=>{
    if(lensDrag?.pointer===e.pointerId) lensDrag.move((lensDrag.y-e.clientY)/lensDrag.rise);
  });
  host.addEventListener('lostpointercapture',e=>{
    if(lensDrag?.pointer===e.pointerId) {lensDrag=null;host.style.cursor='';}
  });
  let down;
  host.addEventListener('pointerdown', e => {down = [e.clientX,e.clientY];});
  host.addEventListener('pointerup', e => {
    if (editing || !down || Math.hypot(e.clientX-down[0],e.clientY-down[1])>5) return;
    const rect = host.getBoundingClientRect(), ray = new T.Raycaster();
    ray.setFromCamera({x:2*(e.clientX-rect.left)/rect.width-1,y:1-2*(e.clientY-rect.top)/rect.height},camera);
    const hit = ray.intersectObjects(scene.children).find(h => h.object.userData.slot);
    if (hit) pick(hit.object.userData.slot);
  });
  renderer.setAnimationLoop(() => {
    if(!dirty) return;
    if(editing) {
      // Isolate the chosen plate in its own frame. Together shows the pair.
      sample.clear();
      for(const [i,part] of groups[editing.id].children.entries()) {
        if(editing.plate==null || i===editing.plate)
          sample.add(new T.Mesh(part.geometry,part.material));
      }
      renderer.render(detail,ortho);
    } else renderer.render(scene,camera);
    dirty=false;
  });
  return {
    edit(options,snap=true) {
      editing=options;
      controls.enabled=!editing;
      orbit.enabled=!!editing;
      if(editing) detailView(snap);
      dirty=true;
    },
    colors(palette) {paints.forEach((m,i)=>m.color.set(palette[i])); dirty=true;},
    mount(id, pieces, paint) {
      const g = groups[id];
      g.clear();
      for (const p of pieces) {
        const idx = p.m==='trim'?2:p.m==='face'?4:paint;
        mesh(g,p.g,paints[idx],id).userData.d = p.d;
      }
      position();
    },
    view(a,id,explode,fromRight) { angle=a; right=fromRight; focus=id; spread=explode; position(); fit(); }
  };
}
