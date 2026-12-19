import {adjust,dragSpan,expand,outline,profileFor,profileValues,roundness,section,siteOf,spanMin,validProfile} from './sections.mjs';
const parts={head:'Helmet',chest:'Chest',chest_back:'Back',upper_arm:'Shoulder',forearm:'Gauntlet',pelvis:'Hip',thigh:'Thigh',shin:'Shin',foot:'Boot'};
const $=id=>document.getElementById(id);
const mm=n=>(n/10).toFixed(1)+' mm';

export function profileEditor(stage,startChange,apply) {
  let axis=0,id=null,values,layout,active=1,drag=null,config;
  const lines=[],panels=[];
  function select(i) {
    active=i;
    lines.forEach((line,k)=>line.classList.toggle('selected',k===i));
    panels.forEach((row,k)=>row.classList.toggle('selected',k===i));
  }
  function place(project) {
    // Use the axis most nearly parallel to the screen, even from the back.
    // Screen left and right reverse as the camera goes around the part.
    const {limits,names}=config;
    const [x,y]=project(0,0,0), width=project(1,0,0), depth=project(0,0,1);
    const dim=+(Math.abs(depth[0]-x)>Math.abs(width[0]-x));
    const [u,v]=dim?depth:width, sign=Math.sign(u-x);
    const dx=(u-x)*sign, dy=(v-y)*sign, rise=y-project(0,1,0)[1];
    layout={project,dim,dx,dy,rise};
    const length=Math.hypot(dx,dy), angle=Math.atan2(dy,dx);
    // Looking along the part hides the stacked handles. 3/4 is a clean
    // inspection mode. Width and Depth restore a centered editing view.
    $('handles').hidden=axis===2 || rise<length*.25;
    for(const [n,k] of ['width','depth','angled'].entries())
      $(k).setAttribute('aria-pressed',n===(axis===2?2:dim));
    const r=roundness(values), mixed=values.slice(9,12).some(v=>v!==r);
    $('roundness').value=r;
    $('roundValue').textContent=mixed?'Mixed':r+'%';
    $('mixed').hidden=!mixed;
    for(let i=0;i<3;i++) {
      const line=lines[i], s=section(values,i,config), j=2*i+dim;
      const [lo,hi]=dim?[s.back,s.front]:[s.left,s.right];
      const start=sign>0?lo:hi;
      const [left,top]=dim?project((s.left+s.right)/2,s.height,start):project(start,s.height,(s.back+s.front)/2);
      line.classList.toggle('short',(hi-lo)*length<108);
      line.style.left=left+'px';
      line.style.top=top+'px';
      line.style.width=(hi-lo)*length+'px';
      line.style.setProperty('--angle',angle+'rad');
      line.querySelector('output').textContent=mm(values[drag?.j===6+i?6+i:j]);
      for(const b of line.querySelectorAll('button')) {
        const idx=b.classList.contains('rise')?6+i:j;
        const mode=dim?config.depth:config.width;
        const positive=(b===line.lastElementChild)===(sign>0);
        const fixed=idx<6 && (mode==='back'?positive:(mode==='front'||mode==='right')&&!positive);
        b.disabled=Boolean(fixed) || limits[idx][0]===limits[idx][1];
        b.setAttribute('aria-valuemin',(idx<6?spanMin(values,idx,config):limits[idx][0])/10);
        b.setAttribute('aria-valuemax',limits[idx][1]/10);
        b.setAttribute('aria-valuenow',values[idx]/10);
        b.setAttribute('aria-label',names[i]+(idx>=6?' height':dim?' depth':' width')+' in mm');
      }
      const panel=panels[i];
      panel.querySelector('polygon').setAttribute('points',outline(values,i,config).map(([u,v])=>u+','+(-v)).join(' '));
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
    if(changed) apply(values);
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
      if(step){e.preventDefault();select(i);startChange();move(index(),values[index()]+step*(e.shiftKey?10:1));}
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
    stage.edit({id,axis,place,config},snap);
  }
  function show(slot,spec,snap=true) {
    id=slot;
    config=profileFor(slot);
    values=expand(validProfile(spec,config)?profileValues(spec):[],config);
    const site=siteOf(slot);
    $('roundLabel').textContent=parts[site]+' roundness';
    $('sectionHelp').textContent={
      foot:'Move sections from heel to toe. Depth changes the height above the sole.',
      forearm:'Roundness runs from wrist to elbow. Raise the wrist to crease the cuff.',
      head:'Shape the face and crown. The visor follows the face.',
      chest:'Depth pushes the front out from the shared seam.',
      chest_back:'Depth pushes the back out from the shared seam.',
      upper_arm:'Shape the dome around the fixed shoulder mount.',
      thigh:'Flare the lower thigh. The top stays clear of the hips.',
      shin:'Widen the ankle to flare the hem. Extra width grows outward to keep the legs clear.',
      pelvis:'The leg openings trim both halves of the hip shell.',
    }[site]+' Drag the center to move a section. Crease adds a sharp bend.';
    panels.forEach((panel,i)=>{
      panel.querySelector('span').textContent=config.names[i];
      panel.querySelector('button').setAttribute('aria-label',config.names[i]+' crease');
      const half=Math.max(...config.limits.slice(0,6).map(pair=>pair[1]))/(20*config.scale)+1.5;
      panel.querySelector('svg').setAttribute('viewBox',[-half,-half,2*half,2*half].join(' '));
    });
    $('limit').textContent='';
    $('corners').hidden=$('editbar').hidden=false;
    $('viewbar').hidden=true;
    $('shape').textContent='View figure';
    document.body.classList.add('editing');
    select(active);
    orient(snap?0:axis,snap);
  }
  function close() {
    id=null;
    drag=null;
    $('corners').hidden=$('handles').hidden=$('editbar').hidden=true;
    $('viewbar').hidden=false;
    $('shape').textContent='Edit outline';
    document.body.classList.remove('editing');
    document.querySelector('.hint').textContent='Pick a part to edit  /  Drag to orbit  /  Scroll to zoom';
    stage.edit(null);
  }
  $('width').onclick=()=>orient(0);
  $('depth').onclick=()=>orient(1);
  $('angled').onclick=()=>orient(2);
  $('done').onclick=close;
  return {show,close,get active(){return !!id;},refresh(slot,spec){if(id) show(slot,spec,false);}};
}
