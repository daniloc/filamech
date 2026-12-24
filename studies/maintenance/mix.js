import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

const stage = document.querySelector('#stage')
const message = document.querySelector('#message')
const views = [...document.querySelectorAll('#camera button:not(#turn)')]
const renderer = new T.WebGLRenderer({antialias: true, alpha: true})
renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
renderer.shadowMap.enabled = true
renderer.shadowMap.type = T.PCFSoftShadowMap
stage.append(renderer.domElement)
const scene = new T.Scene()
const camera = new T.OrthographicCamera(-100,100,100,-100,1,1200)
const controls = new OrbitControls(camera, renderer.domElement)
controls.minZoom = .5
controls.maxZoom = 9
const body = new T.Group()
scene.add(body)
scene.add(new T.HemisphereLight(0xfffdf8,0xb0bec8,1.46))
function light(color, strength, x, y, z) {
  const lamp = new T.DirectionalLight(color, strength)
  lamp.position.set(x,y,z)
  scene.add(lamp)
  return lamp
}
const sun = light(0xfffcf7,2.9,-155,246,186)
sun.castShadow = true
sun.shadow.mapSize.set(2048,2048)
Object.assign(sun.shadow.camera,{left:-125,right:125,top:125,bottom:-125,near:100,far:550})
sun.shadow.normalBias = .07
sun.shadow.bias = -.00005
const fill=light(0xc0dfee,1,140,90,-120)
// Sample the depth buffer at the physical scale of the panel cuts. An
// orthographic projection gives constant spacing in model units per pixel.
const buffer = new T.WebGLRenderTarget(1,1,{
  depthTexture:new T.DepthTexture(1,1), samples:4
})
const uniforms = {
  colorMap:{value:buffer.texture}, zMap:{value:buffer.depthTexture},
  resolution:{value:new T.Vector2()}, pitch:{value:1},
  rangeZ:{value:camera.far-camera.near}
}
const post = new T.Scene()
const quadCamera = new T.OrthographicCamera(-1,1,1,-1,0,1)
const shade = new T.ShaderMaterial({
  uniforms,
  vertexShader:`
    varying vec2 coords;
    void main(){coords=uv; gl_Position=vec4(position.xy,0.,1.);}
  `,
  fragmentShader:`
    uniform sampler2D colorMap,zMap;
    uniform float rangeZ,pitch;
    uniform vec2 resolution;
    varying vec2 coords;
    float z(vec2 delta){
      return -rangeZ*texture2D(zMap,coords+delta/resolution).r;
    }
    float slope(vec2 stepDir,float mid){
      float f=z(stepDir)-mid, b=mid-z(-stepDir);
      return abs(f)<abs(b)?f:b;
    }
    void main(){
      vec4 color=texture2D(colorMap,coords);
      float mid=z(vec2(0.));
      if(color.a>.98 && mid>-rangeZ+.01){
        vec3 n=normalize(vec3(-slope(vec2(1,0),mid),-slope(vec2(0,1),mid),pitch));
        float angle=fract(dot(gl_FragCoord.xy,vec2(.75487766,.56984029)))*6.283;
        vec2 dir=vec2(cos(angle),sin(angle));
        float occ=0.;
        for(int i=0;i<32;i++){
          float t=(float(i)+.5)/32.;
          vec2 q=round(dir*(1.+6.*t*t/pitch));
          vec3 d=vec3(q*pitch,z(q)-mid);
          occ+=max(0.,dot(normalize(d),n)-.04)*max(0.,1.-dot(d,d)/95.);
          dir=mat2(-.737369,.67549,-.67549,-.737369)*dir;
        }
        color.rgb*=exp(-.155*occ);
      }
      gl_FragColor=color;
      #include <colorspace_fragment>
    }
  `
})
post.add(new T.Mesh(new T.PlaneGeometry(2,2),shade))
function draw(){
  if (!stage.clientWidth) return
  const size = renderer.getDrawingBufferSize(uniforms.resolution.value)
  buffer.setSize(size.x,size.y)
  uniforms.pitch.value=(camera.top-camera.bottom)/(camera.zoom*size.y)
  // Keep the key light on the camera side when inspecting the back.
  const direction = Math.atan2(camera.position.x-controls.target.x, camera.position.z-controls.target.z)-Math.atan2(143,300)
  sun.position.set(-155,246,186).applyAxisAngle(camera.up,direction)
  fill.position.set(140,90,-120).applyAxisAngle(camera.up,direction)
  renderer.setRenderTarget(buffer)
  renderer.render(scene,camera)
  renderer.setRenderTarget(null)
  renderer.render(post,quadCamera)
}

controls.addEventListener('change',draw)

let frame = 0
function resize(){
  const w=stage.clientWidth, h=stage.clientHeight
  if (!w || !h) return
  const half=Math.max([111,58,69][frame],[68,65,55][frame]*h/w)
  Object.assign(camera,{left:-half*w/h,right:half*w/h,top:half,bottom:-half})
  camera.updateProjectionMatrix()
  renderer.setSize(w,h,false)
  draw()
}
new ResizeObserver(resize).observe(stage)
function pose(index,back=camera.position.z<controls.target.z){
  frame=index
  views.forEach((b,i)=>b.setAttribute('aria-pressed',i===frame))
  const y=[-12,37,-55][frame]
  controls.target.set(0,y,0)
  camera.position.set(back?-110:143,y+63,back?-300:300)
  camera.zoom=1
  controls.update()
  resize()
}
views.forEach((b,i)=>b.onclick=()=>pose(i))
pose(0,false)
export function showBack(){ pose(1,true) }
document.querySelector('#turn').onclick=()=>{
  camera.position.sub(controls.target).applyAxisAngle(camera.up,Math.PI).add(controls.target)
  controls.update()
}

function unpack(txt, Type) {
  const bytes=Uint8Array.from(atob(txt),c=>c.charCodeAt(0))
  return new Type(bytes.buffer)
}
function makeMesh([color,xyz,triangles]){
  const geometry=new T.BufferGeometry()
  geometry.setAttribute('position',new T.BufferAttribute(unpack(xyz,Float32Array),3))
  geometry.setIndex(new T.BufferAttribute(unpack(triangles,Uint16Array),1))
  const material=new T.MeshStandardMaterial({
    color:new T.Color(...color.map(v=>v/255)).convertSRGBToLinear(),
    flatShading:true,roughness:.7,metalness:.1
  })
  const mesh=new T.Mesh(geometry,material)
  mesh.castShadow=mesh.receiveShadow=true
  return mesh
}
const models = new Map()
async function load(wide) {
  const res=await fetch((wide?'wide/':'')+'cases.json')
  if(!res.ok) throw new Error(res.statusText)
  const variants=await res.json()
  return variants.map(row=>row.map(entry=>entry && makeMesh(entry)))
}

// One selection swaps the helmet and its matched visor together.
const sites=[[4,5],[3],[11],[21],[12],[22],[13],[23],[14],[24]]
let revision=0
export async function display(wide,choices) {
  const token=++revision
  if (!models.has(wide)) {
    message.textContent='Loading the 3D model…'
    models.set(wide,load(wide).catch(err=>{models.delete(wide);throw err}))
  }
  const variants=await models.get(wide)
  if (token!==revision) return
  const assembly=variants[0].slice()
  sites.forEach((ids,j)=>ids.forEach(id=>assembly[id]=variants[choices[j]][id]))
  body.clear()
  body.add(...assembly)
  renderer.shadowMap.needsUpdate=true
  resize()
  message.textContent='Drag to orbit  ·  Right-drag to pan  ·  Scroll to zoom'
}
