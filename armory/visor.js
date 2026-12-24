import {boundVisor,visorLimits} from './sections.mjs';

const $=id=>document.getElementById(id);
const icons=[
  '<rect x="1" y="5" width="30" height="10" rx="5"/>',
  '<path d="M5 3L27 17M5 17L27 3" stroke="currentColor" stroke-width="4" stroke-linecap="round"/>',
  '<path d="M14 1H18V8H30V12H18V19H14V12H2V8H14Z"/>',
  '<path d="M2 2H30V6H18V19H14V6H2Z"/>'
];

export function visorEditor(startChange,save) {
  const head=globalThis.ARMATURE.profiles.head;
  const config=head.visor, configScale=10*head.scale;
  let lens=config.defaults, changing=false;
  const buttons=config.names.map((name,i)=>{
    const button=document.createElement('button');
    button.innerHTML='<svg viewBox="0 0 32 20" aria-hidden="true">'+icons[i]+'</svg>';
    button.append(name);
    button.onclick=()=>{
      if(i===lens[0]) return;
      const next=lens.slice();
      next[0]=i;
      if(i && !lens[0] && lens[2]<=config.defaults[2]) next[2]=72;
      change(next);
    };
    $('lensShapes').append(button);
    return button;
  });
  const sliders=['Width','Height','Vertical position','Stroke'].map((name,k)=>{
    const i=k+1, row=document.createElement('div');
    row.innerHTML='<label for="lens'+i+'">'+name+'</label><output for="lens'+i+'"></output>'+
      '<input type="range" id="lens'+i+'" aria-label="Visor '+name.toLowerCase()+'">';
    const input=row.querySelector('input');
    input.oninput=()=>{
      if(!changing) startChange();
      changing=true;
      const next=lens.slice();
      next[i]=+input.value;
      change(next);
    };
    input.onchange=input.onblur=input.onpointerup=input.onpointercancel=()=>{changing=false;};
    $('lensSliders').append(row);
    return {row,input,output:row.querySelector('output'),i};
  });
  function show(values) {
    lens=values.length?values:config.defaults;
    buttons.forEach((button,i)=>button.setAttribute('aria-pressed',lens[0]===i));
    const limits=visorLimits(lens,config);
    for(const {row,input,output,i} of sliders) {
      row.hidden=i===4 && !lens[0];
      [input.min,input.max]=limits[i];
      input.value=lens[i];
      output.textContent=(i===3 && lens[i]>0?'+':'')+(lens[i]/10).toFixed(1)+' mm';
      input.setAttribute('aria-valuetext',output.textContent);
    }
    $('lensPresets').hidden=!!lens[0];
    $('lensHelp').textContent='Drag the lens up or down from the original eye line. Taller lenses have less room to move.';
  }
  function change(values) {
    if(!changing) startChange();
    show(boundVisor(values,config));
    save();
  }
  $('slit').onclick=()=>change([0,144,14,lens[3],config.defaults[4]]);
  $('wrap').onclick=()=>change([0,192,90,lens[3],config.defaults[4]]);
  function beginDrag() {
    const origin=lens.slice();
    let moved=false;
    return distance=>{
      const next=origin.slice();
      next[3]+=Math.round(distance*configScale);
      const bounded=boundVisor(next,config);
      if(lens[3]===bounded[3]) return;
      if(!moved) startChange();
      moved=true;
      show(bounded);
      save();
    };
  }
  return {show,beginDrag,reset:()=>change(config.defaults), get values(){
    return lens.every((v,i)=>v===config.defaults[i])?[]:lens;
  }};
}
