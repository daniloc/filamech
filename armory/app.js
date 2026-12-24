import {profileEditor} from './profile.js';
import {bootProfile,markFor,profileFor,profileValues,siteOf,validProfile,withOutline} from './sections.mjs';
import {studio,geometry} from './scene.js';

const $ = id => document.getElementById(id);
const sites = {
  head:['Helmet','M4 15V8L9 3h6l5 5v7l-5 6H9z M4 10l8 3 8-3M12 13v5'],
  chest:['Chest','M2 6l6-3 4 3 4-3 6 3-4 12-6 3-6-3z M3 9l9 4 9-4M12 13v8'],
  chest_back:['Back','M3 5l6-2v16l-6-2zM15 3l6 2v12l-6 2z M9 7h6M9 15h6M5 20h3M16 20h3'],
  upper_arm:['Shoulders','M2 16l2-8 4-3h8l4 3 2 8-5 3-2-4H9l-2 4zM4 9l6 2h4l6-2'],
  forearm:['Gauntlets','M5 4h14l2 5-4 12H7L3 9zM4 10h16M6 16h12'],
  pelvis:['Hips','M3 5h18l-1 10-8 5-8-5zM3 9h18M8 9l4 11 4-11'],
  thigh:['Thighs','M5 6l7-3 7 3-2 13-5 2-5-2zM5 7l7 3 7-3M12 10v10'],
  shin:['Shins','M5 4h14l-2 9 2 7H5l2-7zM5 4l7 7 7-7M12 11v9'],
  foot:['Boots','M4 4h8l1 7 7 3 1 6H3zM3 17h18M4 9h8']
};
const paired = ['upper_arm','forearm','thigh','shin','foot'];
const ids = k => paired.includes(k) ? [k+'L',k+'R'] : [k];
const list = Object.keys(sites), slots = list.flatMap(ids);
const styles = k => ['head','foot'].includes(k) ? ['sleek','hero'] :
  [...(k==='pelvis'?[]:['ridge']),'sleek',...(k==='upper_arm'?[]:['hero']),'bare'];
const names = ['Primary','Secondary','Trim','Frame','Face'];
const family = style => style==='gem'?'sleek':style;
const cap = s => s==='sleek' ? 'Envelope' : s[0].toUpperCase()+s.slice(1);
const clone = structuredClone;
const presets = {
  'Envelope': ['#d6dedb','#728285','#174257','#414a50','#f6f4e8','sleek sleek sleek sleek sleek sleek sleek sleek sleek',5,5,0],
  'Kestrel': ['#f1ebd9','#e34e23','#ffb118','#374349','#f6f4e8','sleek ridge hero ridge sleek hero sleek ridge hero',6,5,2],
  'Breakwater': ['#245564','#95c6bb','#ffb53f','#2b353e','#fbf1d9','hero hero ridge ridge ridge sleek ridge hero sleek',10,9,3],
  'Nightjar': ['#443e67','#aaa4c8','#b9f854','#202333','#c5dae7','sleek sleek sleek bare ridge hero hero sleek hero',2,3,1]
};
function make(name) {
  const row = presets[name], modes = row[5].split(' '), out = {};
  list.forEach((k,i) => {
    for(const id of ids(k)) out[id] = [modes[i],row[6],row[7],row[8],1,+(name!=='Envelope' && [3,5,8].includes(i))];
  });
  return {version:1,palette:row.slice(0,5),slots:out};
}
const key = 'mech-armory-1';
function parse(raw) {
  const d = JSON.parse(raw);
  if(d.version!==1 || d.palette.length!==5 || !d.palette.every(c=>/^#[0-9a-f]{6}$/i.test(c))) throw Error();
  const clean = {version:1,palette:d.palette,slots:{}};
  for(const id of slots) {
    const p = d.slots[id];
    if(!Array.isArray(p) || p.length<6 || !styles(siteOf(id)).includes(family(p[0])) ||
       ![10,10,3,1,4].every((max,i)=>Number.isInteger(p[i+1])&&p[i+1]>=0&&p[i+1]<=max)) throw Error();
    if(typeof p.at(-1)==='string' && (siteOf(id)!=='upper_arm' || !/^[0-9]{1,2}$/.test(markFor(p)))) throw Error();
    if(profileValues(p).length && !validProfile(p,profileFor(id))) throw Error();
    clean.slots[id]=p;
  }
  return clean;
}
let design=make('Envelope'), warning='';
try {
  const raw=location.hash==='#envelope' ? null : location.hash ? atob(location.hash.slice(1)) : localStorage.getItem(key);
  if(raw) design=parse(raw);
} catch {warning='Could not read the design. Showing Envelope.';}
let active='forearm', side='Both', angle='3/4', focus=false, exploded=false;
const selected = () => !paired.includes(active)||side==='Both'?ids(active):[active+side[0]];
const current = () => design.slots[selected()[0]];
const split = k => JSON.stringify(design.slots[k+'L'])!==JSON.stringify(design.slots[k+'R']);
const stage = studio($('canvas'), id=>choose(siteOf(id), id.endsWith('R')?'Right':'Left'));
const profile = profileEditor(stage,checkpoint,values=>{
  for(const id of selected()) design.slots[id]=withOutline(design.slots[id],values);
  assembly();update(45);
});
$('shape').onclick=()=>profile.active ? profile.close() : profile.show(selected()[0],current());
$('editVisor').onclick=()=>profile.show(selected()[0],current(),true,true);
$('resetShape').onclick=()=>profile.resetPart() || change(()=>{
  for(const id of selected()) {
    const lens=id==='head'?profileValues(design.slots[id]).slice(15):[];
    design.slots[id]=withOutline(design.slots[id],lens.length?[...profileFor(id).defaults,...lens]:[]);
  }
});
const boot=$('bootProfile');
let sizingBoot=false;
boot.oninput=()=>{
  if(!sizingBoot){checkpoint();sizingBoot=true;}
  $('bootValue').textContent=boot.value+'%';
  for(const id of selected()) design.slots[id]=withOutline(design.slots[id],[+boot.value]);
  assembly();update(45);
};
boot.onchange=boot.onblur=boot.onpointercancel=()=>{sizingBoot=false;};
const undo=[], redo=[];
if(split(active)) side='Left';
let timer, toast, rendering=false, queued=false, failed=false;
function status(text, delay=2600) {
  clearTimeout(toast);
  $('status').textContent=text;
  if(delay) toast=setTimeout(()=>$('status').textContent='',delay);
}
function save() {
  try {
    localStorage.setItem(key,JSON.stringify(design));
    if(location.hash) history.replaceState(null,'',location.pathname);
  } catch {}
}
function checkpoint() {
  undo.push(clone(design));
  if(undo.length>60) undo.shift();
  redo.length=0;
}
function change(mutator) {
  checkpoint();
  mutator();
  if(side==='Both' && paired.includes(active) && split(active)) side='Left';
  sync();
}
function edit(index,value) {
  for(const id of selected()) design.slots[id][index]=value;
}
function step(from,to) {
  if(!from.length) return;
  to.push(design); design=from.pop();
  if(side==='Both' && paired.includes(active) && split(active)) side='Left';
  sync();
}
$('undo').onclick=()=>step(undo,redo);
$('redo').onclick=()=>step(redo,undo);
document.addEventListener('keydown',e=>{
  if((e.ctrlKey||e.metaKey) && e.key.toLowerCase()==='z') {
    e.preventDefault(); $(e.shiftKey?'redo':'undo').click();
  }
});
async function post(path,data) {
  const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  if(r.status===422) throw Object.assign(Error(await r.text()),{weakContact:true});
  if(!r.ok) throw Error(r.status);
  return r;
}
// Keep separate meshes for the left and right interior marks.
const cache=new Map(), mounted=new Map();
function modelKey(id,spec) {
  const [style,w,d,n,window] = spec, k=siteOf(id), mark=markFor(spec);
  if(family(style)==='sleek') return [id,style,...profileValues(spec)].join('/');
  if(k==='upper_arm' && style==='ridge' && mark) return [id,w,d,mark].join('/');
  return [id,style,...(style==='ridge'?[w,d,n,k==='chest'?window:0]:[])].join('/');
}
async function render() {
  // While a drag is in progress, show each completed mesh and queue only the
  // latest position. Waiting for pointer movement to stop freezes the preview.
  timer=null;
  if(rendering){queued=true;return;}
  rendering=true;
  const jobs = new Map(), targets = new Map();
  for(const id of slots) {
    const spec=design.slots[id], key=modelKey(id,spec);
    jobs.set(key,[id,spec.slice()]);
    targets.set(id,[key,spec[5]]);
  }
  failed=false;
  try {
    for(const [key,[id,spec]] of jobs){
      if(!cache.has(key)) {
        const request = post('preview',{slot:id,spec}).then(r=>r.json())
          .then(data=>data.map(p=>({m:p.m,d:p.d,g:geometry(p,spec[0]==='gem')})))
          .catch(e=>{cache.delete(key);throw e;});
        cache.set(key,request);
      }
    }
    await Promise.all([...jobs.keys()].map(k=>cache.get(k)));
    for(const [slot,[key,paint]] of targets) {
      if(mounted.get(slot)!==key+':'+paint) {
        stage.mount(slot,await cache.get(key),paint);
        mounted.set(slot,key+':'+paint);
      }
    }
    for(const [k,promise] of cache) if(!jobs.has(k)) {
      cache.delete(k); promise.then(ps=>ps.forEach(p=>p.g.dispose()),()=>{});
    }
    if($('status').textContent==='Assembling armor…') status(warning);
    else if($('status').textContent.startsWith('Preview failed')) status('');
  } catch {
    failed=true;
    status('Preview failed. Run armature view and reload this page.',0);
  } finally {
    rendering=false;
    if(queued){queued=false;clearTimeout(timer);timer=setTimeout(render,0);}
  }
}
function update(delay=0) {
  stage.colors(design.palette);
  if(!delay || !timer){
    clearTimeout(timer);
    timer=setTimeout(render,delay);
  }
  const n=slots.filter(id=>design.slots[id][0]!=='bare').length;
  $('count').textContent=n+' / '+slots.length+' fitted';
  const match=Object.keys(presets).find(k=>JSON.stringify(make(k))===JSON.stringify(design));
  $('title').textContent=match||'Custom build';
  press('presets',match);
  $('undo').disabled=!undo.length;
  $('redo').disabled=!redo.length;
  save();
}
function button(parent,name,click,text=name) {
  const b=document.createElement('button');
  b.dataset.key=name; b.textContent=text; b.onclick=click; $(parent).append(b);
  return b;
}
function press(parent,k) {
  for(const b of $(parent).children) b.setAttribute('aria-pressed',b.dataset.key===k);
}
function view() {
  press('views',angle);
  $('focus').setAttribute('aria-pressed',focus);
  $('explode').setAttribute('aria-pressed',exploded);
  stage.view(angle,focus?selected()[0]:null,exploded,side==='Right');
}
function choose(k,which) {
  const keepEditing=profile.active;
  profile.close();
  active=k;
  side=paired.includes(k)&&split(k)?which||'Left':'Both';
  if(k==='chest_back') angle='Back';
  else if(angle==='Side' && !paired.includes(k)) angle='3/4';
  else if(angle==='Back' && ['head','chest','pelvis'].includes(k)) angle='3/4';

  $('part').closest('aside').scrollTop=0;
  inspector(); view();
  if(keepEditing && !$('profile').hidden) profile.show(selected()[0],current());
}
for(const a of ['Front','3/4','Side','Back']) button('views',a,()=>{angle=a;view();});
$('focus').onclick=()=>{focus=!focus;view();};
$('explode').onclick=()=>{exploded=!exploded;view();};
for(const [name,row] of Object.entries(presets)) {
  const b=button('presets',name,()=>change(()=>{design=make(name);side='Both';}));
  b.innerHTML+= '<i>'+row.slice(0,4).map(c=>'<span style="--c:'+c+'"></span>').join('')+'</i>';
}
$('shuffle').onclick=()=>change(()=>{
  const rand=n=>Math.floor(Math.random()*n);
  for(const k of list) {
    const options=styles(k).filter(v=>v!=='bare');
    const spec=[options[rand(options.length)],rand(11),rand(11),rand(4),rand(2),rand(2)];
    for(const id of ids(k)) design.slots[id]=spec.slice();
  }
  side='Both';
});
for(const [k,[label,path]] of Object.entries(sites)) {
  const b=button('slots',k,()=>choose(k));
  b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+path+'"/></svg>'+label+'<small></small>';
}
for(const v of ['Left','Both','Right']) button('sides',v,()=>{
  if(v==='Both'&&split(active)) {
    const source=current().slice();
    change(()=>{side=v;for(const id of selected())design.slots[id]=source.slice();});
  } else {side=v;inspector();}
  view();
});
function slider(label,idx,max) {
  const l=document.createElement('label'), input=document.createElement('input'),out=document.createElement('output');
  input.type='range';input.min=0;input.max=max;input.value=current()[idx];
  input.setAttribute('aria-label',label);
  out.textContent=input.value;
  let editing=false;
  input.oninput=()=>{
    if(!editing){checkpoint();editing=true;}
    out.textContent=input.value;edit(idx,+input.value);update(65);assembly();
  };
  input.onchange=()=>{editing=false;};
  l.append(label,out,input);$('sliders').append(l);
}
$('gem').onchange=e=>change(()=>edit(0,e.target.checked?'gem':'sleek'));
$('window').onchange=e=>change(()=>edit(4,+e.target.checked));
function showMark() {
  const on = active==='upper_arm' && markFor(current());
  $('sliders').lastChild.hidden=!!on;
  if(current()[0]==='ridge') $('description').textContent=on?
    'Engraved in place of vents. Clear the number to restore them.':
    active==='upper_arm'?'Enter one or two digits to engrave the outer face in place of vents.':'Adjust the outer plates. The mounts stay fixed.';
}
let marking=false;
$('mark').oninput=e=>{
  if(!marking){checkpoint();marking=true;}
  const value=e.target.value.replace(/[^0-9]/g,'').slice(0,2);
  e.target.value=value;
  for(const id of selected()) {
    const p=design.slots[id];
    design.slots[id]=withOutline(p,profileValues(p),value);
  }
  angle='Side';
  assembly();showMark();update(80);view();
};
$('mark').onblur=()=>{marking=false;};
function assembly() {
  press('slots',active);
  for(const b of $('slots').children) {
    const k=b.dataset.key;
    b.querySelector('small').textContent=paired.includes(k)&&split(k)?'Split':cap(design.slots[ids(k)[0]][0]);
  }
}
function inspector() {
  assembly();
  const [style,,,,window,paint]=current(),mark=markFor(current());
  $('part').textContent=sites[active][0];
  $('zone').textContent='Part '+String(list.indexOf(active)+1).padStart(2,'0')+' / '+String(list.length).padStart(2,'0');
  $('sides').hidden=!paired.includes(active);
  press('sides',side);
  const both=$('sides').children[1];
  both.textContent=split(active)?'Mirror':'Both';
  both.title='Use this side on both limbs';
  $('styles').replaceChildren();
  for(const s of styles(active)) button('styles',s,()=>change(()=>edit(0,s)),cap(s));
  press('styles',family(style));
  $('gemControl').hidden=family(style)!=='sleek';
  $('gem').checked=style==='gem';
  const editable=family(style)==='sleek' && !!profileFor(active);
  $('profile').hidden=!editable;
  $('editVisor').hidden=!editable || active!=='head';
  if(editable) profile.refresh(selected()[0],current());
  else if(profile.active) profile.close();
  const dial=editable && profileFor(active).dial;
  $('bootControls').hidden=!dial;
  if(dial) {
    boot.min=dial.min;boot.max=dial.max;
    boot.value=bootProfile(profileValues(current()),profileFor(active));
    $('bootValue').textContent=boot.value+'%';
  }
  if(!profile.active) {
    $('shape').textContent=dial?'Inspect boot':'Edit outline';
    $('resetShape').textContent=dial?'Reset profile':'Reset outline';
  }
  $('sculpt').hidden=style!=='ridge';
  $('sliders').replaceChildren();
  slider(active==='forearm'?'Cuff width':'Width',1,10);
  slider(active==='forearm'?'Flare':'Depth',2,10);
  slider('Vents',3,3);
  $('markbox').hidden=active!=='upper_arm';
  $('mark').value=mark||'';
  $('window').checked=!!window;
  $('window').parentElement.hidden=active!=='chest';
  $('description').textContent=style==='bare'?'Exposed frame. This part is omitted from the kit.':
    style==='hero'?(['forearm','foot'].includes(active)?'Faceted armor printed in a single color.':'Faceted armor. Separate inserts use the trim spool.'):'A continuous shell shaped by smooth cross-sections.';
  if(style==='gem') $('description').textContent='Staggered rows of flat triangular faces, cut into the printed shell.';
  if(editable) $('description').textContent='Move and resize three sections. The mounting points stay fixed.';
  if(dial) $('description').textContent='The toe, heel and sole grow together. The ankle socket stays fixed.';
  showMark();
  $('piece').hidden=$('paints').hidden=style==='bare';
  $('piece').textContent='↓  Save '+(selected().length===2?'pair':'part');
  $('paints').replaceChildren('Shell');
  names.forEach((n,i)=>{
    const b=button('paints',String(i),()=>change(()=>edit(5,i)),'');
    b.style.setProperty('--c',design.palette[i]);b.title=n;b.setAttribute('aria-label',n+' shell');
    b.setAttribute('aria-pressed',paint===i);
  });
}
function palette() {
  $('palette').replaceChildren();
  names.forEach((n,i)=>{
    const l=document.createElement('label'), c=document.createElement('input'), out=document.createElement('output');
    l.innerHTML='<span class="dot"></span>'+n;
    c.type='color'; c.value=design.palette[i]; c.setAttribute('aria-label',n+' filament');
    const show=()=>{l.style.setProperty('--c',c.value);out.textContent=c.value;};
    let editing=false;
    c.oninput=()=>{
      if(!editing){checkpoint();editing=true;}
      design.palette[i]=c.value;show();inspector();update();
    };
    c.onchange=()=>{editing=false;};
    show();l.append(c,out);$('palette').append(l);
  });
}
function sync() {inspector();palette();update();}
window.addEventListener('hashchange',()=>{
  if(!location.hash) return;
  try {
    const linked=location.hash==='#envelope'?make('Envelope'):parse(atob(location.hash.slice(1)));
    change(()=>{design=linked;side='Both';});
    status('Design opened');
  } catch {status('Invalid design link');}
});
$('share').onclick=async()=>{
  const url=location.href.split('#')[0]+'#'+btoa(JSON.stringify(design));
  try {await navigator.clipboard.writeText(url);status('Design link copied');}
  catch {prompt('Copy your design link',url);}
};
$('open').onchange=async e=>{
  const file=e.target.files[0]; if(!file)return;
  try {
    const d=parse(await file.text());
    change(()=>{design=d;side='Both';});
    status('Design opened');
  } catch {status('Choose a valid design.json from a kit ZIP.');}
  e.target.value='';
};
async function download(ids,name) {
  if(failed) {status('Preview unavailable. Reload to retry.');return;}
  $('kit').disabled=$('piece').disabled=true;
  status('Packing print files…',0);
  try {
    const r=await post('kit',{design,selected:ids});
    const a=document.createElement('a');
    a.download=name+'.zip';a.href=URL.createObjectURL(await r.blob());a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);status('ZIP ready · Open armor.3mf in Bambu Studio, or use the STLs');
  } catch(e) {status(e.weakContact?e.message:'Export failed. Check that armature view is running.',e.weakContact?0:5000);}
  finally {$('kit').disabled=$('piece').disabled=false;}
}
$('kit').onclick=()=>download(slots,'armory-kit');
$('piece').onclick=()=>download(selected(),'armory-'+active);
sync(); view();
