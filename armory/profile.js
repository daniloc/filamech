import {visorEditor} from './visor.js';
import {adjust,combinePlates,dragSpan,shinPlates,expand,outline,profileFor,profileValues,roundness,section,siteOf,spanMin,validProfile} from './sections.mjs';
const parts={head:'Helmet',chest:'Chest',chest_back:'Back',upper_arm:'Shoulder',forearm:'Gauntlet',pelvis:'Hip',thigh:'Thigh',shin:'Shin',foot:'Boot'};
const $=id=>document.getElementById(id);
const mm=n=>(n/10).toFixed(1)+' mm';

export function profileEditor(stage,startChange,apply) {
  let axis=0,id=null,values,layout,active=1,drag=null,config;
  const lines=[],panels=[];
  let plate=null, pair, names, editingVisor=false;
  const visor=visorEditor(startChange,storeOutline);
  function helmetMode(on) {
    editingVisor=on;
    $('shellTab').setAttribute('aria-pressed',!on);
    $('visorTab').setAttribute('aria-pressed',on);
    $('visorControls').hidden=!on;
    $('corners').hidden=on;
    $('width').textContent=on?'Front':'Width';
    $('depth').textContent=on?'Side':'Depth';
    if(config.visor) $('resetShape').textContent=on?'Reset visor':'Reset shell';
  }
  $('shellTab').onclick=()=>{helmetMode(false);orient(0);};
  $('visorTab').onclick=()=>{helmetMode(true);orient(0);};
  const plateButtons=[$('linked'),$('shinPlate'),$('calfPlate')];
  function plateControls() {
    names=plate==null?config.names:plate===0?['Ankle','Mid shin','Upper shin']:['Ankle','Mid calf','Upper calf'];
    panels.forEach((panel,i)=>{
      panel.querySelector('span').textContent=names[i];
      panel.querySelector('button').setAttribute('aria-label',names[i]+' crease');
    });
    const split=plate!=null && combinePlates(pair).length===30;
    $('linked').textContent=split?'Match both':'Together';
    $('linked').title=split?'Copy the selected outline to both plates':'Edit the front and back as one outline';
    plateButtons.forEach((button,i)=>button.setAttribute('aria-pressed',(plate??-1)===i-1));
    $('resetShape').textContent=plate==null?'Reset outline':plate===0?'Reset shin':'Reset calf';
    $('roundLabel').textContent=(plate===1?'Calf':parts[siteOf(id)])+' roundness';
    if(config.seams) $('sectionHelp').textContent=plate==null?
      'Widen the ankle to flare the hem. Pick Shin or Calf to shape one plate.':
      (plate===0?'Front shin':'Rear calf')+' only. '+(split?'Match both copies this outline to both plates.':'The other plate keeps its shape.');
  }
  function storeOutline() {
    if(config.visor) return apply([...values,...visor.values]);
    if(plate==null) return apply(values);
    pair[plate]=values;
    plateControls();
    apply(combinePlates(pair));
  }
  plateButtons.forEach((button,i)=>button.onclick=()=>{
    const next=i===0?null:i-1;
    if(next===plate) return;
    if(plate==null) pair=[values,values];
    if(next==null && combinePlates(pair).length===30) {
      startChange();
      pair=[values,values];
      apply(values);
    }
    plate=next;
    values=pair[plate??0];
    plateControls();
    $('limit').textContent='';
    orient(axis);
  });
  function select(i) {
    active=i;
    lines.forEach((line,k)=>line.classList.toggle('selected',k===i));
    panels.forEach((row,k)=>row.classList.toggle('selected',k===i));
  }
  function place(project) {
    // Use the axis most nearly parallel to the screen, even from the back.
    // Screen left and right reverse as the camera goes around the part.
    const {limits}=config;
    const [x,y]=project(0,0,0), width=project(1,0,0), depth=project(0,0,1);
    const dim=+(Math.abs(depth[0]-x)>Math.abs(width[0]-x));
    const [u,v]=dim?depth:width, sign=Math.sign(u-x);
    const dx=(u-x)*sign, dy=(v-y)*sign, rise=y-project(0,1,0)[1];
    layout={project,dim,dx,dy,rise};
    const length=Math.hypot(dx,dy), angle=Math.atan2(dy,dx);
    // Looking along the part hides the stacked handles. 3/4 is a clean
    // inspection mode. Width and Depth restore a centered editing view.
    $('handles').hidden=editingVisor || axis===2 || rise<length*.25;
    for(const [n,k] of ['width','depth','angled'].entries())
      $(k).setAttribute('aria-pressed',n===(axis===2?2:dim));
    if(config.dial) {
      $('handles').hidden=true;
      return;
    }
    const r=roundness(values), mixed=values.slice(9,12).some(v=>v!==r);
    $('roundness').value=r;
    $('roundValue').textContent=mixed?'Mixed':r+'%';
    $('mixed').hidden=!mixed;
    for(let i=0;i<3;i++) {
      const line=lines[i], s=section(values,i,config), j=2*i+dim;
      if(plate===0) s.back=config.seams[0];
      if(plate===1) s.front=config.seams[1];
      const halfDepth=dim && plate!=null;
      const span=halfDepth?(s.front-s.back)*10*config.scale:values[j];
      const measure=(idx,value)=>halfDepth && idx===j?span+(value-values[j])/2:value;
      const [lo,hi]=dim?[s.back,s.front]:[s.left,s.right];
      const start=sign>0?lo:hi;
      const [left,top]=dim?project((s.left+s.right)/2,s.height,start):project(start,s.height,(s.back+s.front)/2);
      line.classList.toggle('short',(hi-lo)*length<108);
      line.style.left=left+'px';
      line.style.top=top+'px';
      line.style.width=(hi-lo)*length+'px';
      line.style.setProperty('--angle',angle+'rad');
      line.querySelector('output').textContent=mm(drag?.j===6+i?values[6+i]:span);
      for(const b of line.querySelectorAll('button')) {
        const idx=b.classList.contains('rise')?6+i:j;
        const mode=halfDepth?(plate===0?'front':'back'):dim?config.depth:config.width;
        const positive=(b===line.lastElementChild)===(sign>0);
        const fixed=idx<6 && (mode==='back'?positive:(mode==='front'||mode==='right')&&!positive);
        b.disabled=Boolean(fixed) || limits[idx][0]===limits[idx][1];
        b.setAttribute('aria-valuemin',measure(idx,idx<6?spanMin(values,idx,config):limits[idx][0])/10);
        b.setAttribute('aria-valuemax',measure(idx,limits[idx][1])/10);
        b.setAttribute('aria-valuenow',measure(idx,values[idx])/10);
        b.setAttribute('aria-label',names[i]+(idx>=6?' height':dim?' depth':' width')+' in mm');
      }
      const panel=panels[i];
      const ring=outline(values,i,config).filter(([,z])=>plate==null || (plate===0?z>=-1e-6:z<=1e-6));
      panel.querySelector('polygon').setAttribute('points',ring.map(([u,v])=>u+','+(-v)).join(' '));
      panel.querySelector('small').textContent=mm(values[6+i]);
      const crease=panel.querySelector('button');
      crease.disabled=siteOf(id)==='forearm' && i===0 && !values[6];
      crease.title=crease.disabled?'Raise the wrist section to crease the cuff.':'Make a crisp break in the lengthwise outline.';
      crease.setAttribute('aria-pressed',!!values[12+i]);
    }
  }
  function redraw() {place(layout.project);}
  function move(j,v) {
    const result=adjust(values,j,v,config);
    $('limit').textContent=result.message;
    const changed=values!==result.values;
    values=result.values;
    redraw();
    if(changed) storeOutline();
  }
  function grip(line,i,dir) {
    const b=document.createElement('button');
    b.className=dir?'edge':'rise';
    if(!dir) b.innerHTML='<span>↕</span><output></output>';
    b.setAttribute('role','slider');
    b.setAttribute('aria-orientation',dir?'horizontal':'vertical');
    const index=()=>dir?2*i+layout.dim:6+i;
    b.onpointerdown=e=>{
      if(b.disabled || e.button || !e.isPrimary || drag) return;
      b.setPointerCapture(e.pointerId);
      select(i);
      const {dx,dy,rise}=layout;
      drag={j:index(),x:e.clientX,y:e.clientY,from:values[index()],moved:false,
            vx:dir*dx,vy:dir?dir*dy:-rise};
      $('limit').textContent='';
      redraw();
    };
    b.onpointermove=e=>{
      if(!drag || !b.hasPointerCapture(e.pointerId)) return;
      const {vx,vy}=drag, px=Math.hypot(vx,vy);
      const delta=((e.clientX-drag.x)*vx+(e.clientY-drag.y)*vy)/px;
      if(!drag.moved && Math.abs(delta)>1){startChange();drag.moved=true;}
      if(drag.moved) move(drag.j,dragSpan(drag.from,drag.j,delta*10*config.scale/px,config));
    };
    b.onlostpointercapture=()=>{drag=null;redraw();};
    b.onkeydown=e=>{
      const step={ArrowLeft:-1,ArrowRight:1,ArrowUp:1,ArrowDown:-1}[e.key];
      if(!step) return;
      e.preventDefault();
      select(i);
      startChange();
      const halfDepth=dir && layout.dim && plate!=null;
      move(index(),values[index()]+step*(e.shiftKey?10:1)*(halfDepth?2:1));
    };
    line.append(b);
  }
  for(let i=0;i<3;i++) {
    const line=document.createElement('div');
    line.className='span';
    for(const dir of [-1,0,1]) grip(line,i,dir);
    lines.push(line);
    $('handles').append(line);

    const panel=document.createElement('div');
    panel.className='sectionRow';
    panel.innerHTML='<svg viewBox="-16 -16 32 32" aria-hidden="true"><polygon/></svg>'+
      '<strong><span></span> <small></small></strong><button>Crease</button>';
    panel.onpointerdown=()=>select(i);
    panel.querySelector('button').onclick=()=>{select(i);startChange();move(12+i,1-values[12+i]);};
    panels.push(panel);
    $('sections').prepend(panel);
  }
  const slider=$('roundness');
  let changing=false;
  slider.oninput=()=>{
    if(!changing){startChange();changing=true;}
    move(9,+slider.value);
  };
  slider.onchange=slider.onblur=slider.onpointerup=slider.onpointercancel=()=>{changing=false;};
  function orient(dim,snap=true) {
    axis=dim;
    document.querySelector('.hint').textContent='Drag to orbit  /  Shift-drag to pan  /  Scroll to zoom';
    stage.edit({id,axis,place,config,plate,dragLens:editingVisor?visor.beginDrag:null},snap);
  }
  function show(slot,spec,snap=true,openVisor=false) {
    id=slot;
    config=profileFor(slot);
    const raw=validProfile(spec,config)?profileValues(spec):[];
    const site=siteOf(slot);
    $('plates').hidden=!config.seams;
    if(snap || !config.seams) plate=null;
    if(config.dial) {
      editingVisor=false;
      $('headTabs').hidden=$('visorControls').hidden=$('corners').hidden=true;
      $('resetShape').textContent='Reset profile';
      $('width').textContent='Front';
      $('depth').textContent='Side';
    } else if(config.visor) {
      visor.show(raw.slice(15));
      values=expand(raw.slice(0,15),config);
    } else if(config.seams) {
      pair=shinPlates(raw,config);
      if(raw.length===30 && plate==null) plate=0;
      values=pair[plate??0];
    } else values=expand(raw,config);
    if(!config.seams && !config.dial) $('sectionHelp').textContent={
      forearm:'Roundness runs from wrist to elbow. Raise the wrist to crease the cuff.',
      head:'Pull the crown up for a tall dome or down for a low cap. Use Depth to project the brow.',
      chest:'Depth pushes the front out from the shared seam.',
      chest_back:'Depth pushes the back out from the shared seam.',
      upper_arm:'Shape the dome around the fixed shoulder mount.',
      thigh:'Flare the lower thigh. The top stays clear of the hips.',
      pelvis:'The leg openings trim both halves of the hip shell.',
    }[site]+' Drag the center to move a section. Crease adds a sharp bend.';
    if(!config.dial) plateControls();
    panels.forEach(panel=>{
      const half=Math.max(...config.limits.slice(0,6).map(pair=>pair[1]))/(20*config.scale)+1.5;
      panel.querySelector('svg').setAttribute('viewBox',[-half,-half,2*half,2*half].join(' '));
    });
    $('limit').textContent='';
    $('headTabs').hidden=!config.visor;
    if(!config.dial) helmetMode(!!config.visor && (snap?openVisor:editingVisor));
    $('editbar').hidden=false;
    $('viewbar').hidden=true;
    $('shape').textContent='View figure';
    document.body.classList.add('editing');
    select(active);
    orient(snap?(config.dial?2:0):axis,snap);
  }
  function close() {
    if(id) helmetMode(false);
    $('headTabs').hidden=true;
    id=null;
    plate=null;
    $('resetShape').textContent=config?.dial?'Reset profile':'Reset outline';
    drag=null;
    $('corners').hidden=$('handles').hidden=$('editbar').hidden=true;
    $('viewbar').hidden=false;
    $('shape').textContent=config?.dial?'Inspect boot':'Edit outline';
    document.body.classList.remove('editing');
    document.querySelector('.hint').textContent='Pick a part to edit  /  Drag to orbit  /  Scroll to zoom';
    stage.edit(null);
  }
  $('width').onclick=()=>orient(0);
  $('depth').onclick=()=>orient(1);
  $('angled').onclick=()=>orient(2);
  $('done').onclick=close;
  function resetPart() {
    if(editingVisor) {visor.reset();return true;}
    if(plate==null && !(id && config.visor)) return false;
    startChange();
    values=config.defaults;
    storeOutline();
    $('limit').textContent='';
    redraw();
    return true;
  }
  return {show,close,resetPart,get active(){return !!id;},refresh(slot,spec){if(id) show(slot,spec,false);}};
}
