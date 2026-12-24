// A slot stores its style, four kit settings and paint, then the outline and
// an optional Ridge shoulder number. Keep the number when switching finishes.
const gauntlet=globalThis.ARMATURE.profiles?.forearm ?? globalThis.ARMATURE.gauntlet;
export const siteOf=id=>id.replace(/[LR]$/,'');
export const profileFor=id=>globalThis.ARMATURE.profiles?.[siteOf(id)] ?? (siteOf(id)==='forearm'?gauntlet:null);
export const markFor=spec=>typeof spec.at(-1)==='string'?spec.at(-1):'';
export const profileValues=spec=>spec.slice(6,markFor(spec)?-1:undefined);
export const withOutline=(spec,values,mark=markFor(spec))=>[...spec.slice(0,6),...values,...(mark?[mark]:[])];

export const expand=(p,c=gauntlet)=>[...p,...c.defaults.slice(p.length)];
export const spanMin=(p,j,c=gauntlet)=>Math.max(c.limits[j][0],c.floor?.[p[9+Math.floor(j/2)]]??0);

export function section(p,i,c=gauntlet) {
  const {rows,defaults,scale,depth}=c;
  const [y,x0,x1,z0,z1]=rows[i];
  const dx=(p[2*i]-defaults[2*i])/(20*scale), dz=(p[2*i+1]-defaults[2*i+1])/(10*scale);
  const left=c.width==='right'?0:Math.min(dx,(c.symmetricLimit??Infinity)/(20*scale));
  const back=depth==='front'?0:depth==='back'?dz:dz/2;
  return {height:y+(p[i+6]-defaults[i+6])/(10*scale),left:x0-left,right:x1+2*dx-left,back:z0-back,front:z1+dz-back};
}

// Convert pointer travel (printed tenths) to span. Once the inner edge
// reaches its clearance limit, the outer edge takes all further movement.
export function dragSpan(from,j,travel,c) {
  if(j>=6) return from+travel;
  if(j%2) return from+travel*(c.depth==='both'?2:1);
  if(c.width==='right') return from+travel;
  if(c.symmetricLimit==null) return from+2*travel;
  const stop=c.defaults[j]+c.symmetricLimit;
  const offset=from-stop;
  const edge=(offset<0?offset/2:offset)+travel;
  return stop+(edge<0?2*edge:edge);
}

// Normalized end views of the control sections, before mechanical cutouts.
const shapes=new Map();
export function outline(p,i,c=gauntlet) {
  const s=section(p,i,c), round=p[i+9], quadrant=c.quadrant;
  const key=quadrant+'/'+round;
  if(!shapes.has(key)) {
    const ring=[];
    for(let j=0;j<4*quadrant;j++) {
      const a=j*Math.PI/(2*quadrant), x=Math.cos(a), z=Math.sin(a), power=200/round;
      const size=round ? (Math.abs(x)**power+Math.abs(z)**power)**(1/power) : Math.max(Math.abs(x),Math.abs(z));
      ring.push([x/size,z/size]);
    }
    shapes.set(key,ring);
  }
  if(c.maxSlope) return shapes.get(key).map(([x,z])=>[x*(x<0?-s.left:s.right),z*(z<0?-s.back:s.front)]);
  const w=(s.right-s.left)/2,d=(s.front-s.back)/2;
  return shapes.get(key).map(([x,z])=>[x*w,z*d]);
}

function obstacle(p,c) {
  for(let i=1;i<3;i++) {
    if(p[i+6]-p[i+5]<c.minGap) return 'Leave '+(c.minGap/10)+' mm between sections.';
    if(!c.maxSlope) continue;
    // The gauntlet's grip is slightly off center. Use the same rays as the loft.
    const a=outline(p,i-1,c), b=outline(p,i,c);
    const lower=section(p,i-1,c), upper=section(p,i,c);
    const allowed=c.maxSlope*(upper.height-lower.height);
    for(let j=0;j<a.length;j++) {
      const dx=Math.max(0,Math.abs(b[j][0])-Math.abs(a[j][0]));
      const dz=Math.max(0,Math.abs(b[j][1])-Math.abs(a[j][1]));
      if(Math.hypot(dx,dz)>allowed+1e-8) return 'Spread the sections apart to avoid a steep overhang.';
    }
  }
  return '';
}

// Match the insert's printable window. Leave enough space above and below
// the opening, and keep the bars of the three symbols distinct.
export function visorLimits([kind,,height],c) {
  const limits=c.limits.map(pair=>pair.slice());
  const travel=Math.min(limits[3][1],c.halfWindow-Math.ceil(height/2));
  limits[3]=[-travel,travel];
  if(kind) {
    limits[1][1]=c.symbolWidth;
    limits[2][0]=c.symbolHeight;
    limits[4][1]=Math.min(limits[4][1],Math.floor(height*2/5));
  }
  return limits;
}

export function boundVisor(values,c) {
  const result=values.slice();
  for(const i of [0,1,2,3,4]) {
    const [low,high]=visorLimits(result,c)[i];
    result[i]=Math.min(high,Math.max(low,result[i]));
  }
  return result;
}

// v1 boots stored six spans before their station heights. Preserve their
// overall size in the dial, just like end_profiles.boot_bulk on export.
export function bootProfile(p,c) {
  const {min,max,default:base}=c.dial;
  if(!p.length) return base;
  if(p.length===1) return p[0];
  const bulk=p.slice(0,6).reduce((v,x,i)=>v+x-c.defaults[i],base);
  return Math.max(min,Math.min(max,bulk));
}

export function validProfile(spec,c=gauntlet) {
  const p=profileValues(spec);
  if(c?.dial && p.length===1)
    return Number.isInteger(p[0]) && p[0]>=c.dial.min && p[0]<=c.dial.max;
  if(c?.visor && p.length===20) {
    const lens=p.slice(15);
    return lens.every(Number.isInteger) && boundVisor(lens,c.visor).every((v,i)=>v===lens[i])
      && validProfile(withOutline(spec,p.slice(0,15)),c);
  }
  if(c?.seams && p.length===30) return [0,15].every(start=>
    validProfile(withOutline(spec,p.slice(start,start+15)),c));
  if(!c || !(p.length===c.limits.length || (c.floor && p.length===6))) return false;
  if(!p.every((v,j)=>Number.isInteger(v)&&v>=c.limits[j][0]&&v<=c.limits[j][1])) return false;
  if(p.length===6) return true;
  if(!c.floor && new Set(p.slice(9,12)).size!==1) return false;
  return p.slice(0,6).every((v,j)=>v>=spanMin(p,j,c)) && !obstacle(p,c);
}

// A single outline still shapes both plates. Store front then rear only
// when the two diverge, so earlier recipes remain directly editable.
export function shinPlates(values,c) {
  if(values.length===30) return [values.slice(0,15),values.slice(15)];
  const pair=expand(values,c);
  return [pair,pair];
}
export function combinePlates([front,back]) {
  return front.every((v,i)=>v===back[i]) ? front : [...front,...back];
}

// Keep mixed legacy roundness settings until the slider moves.
export const roundness=p=>p.slice(9,12).sort((a,b)=>a-b)[1];

export function adjust(p,j,wanted,c=gauntlet) {
  const rounding=j>=9 && j<12;
  const [lo,hi]=c.limits[j], lower=j<6?spanMin(p,j,c):lo;
  const end=Math.max(lower,Math.min(hi,Math.round(wanted)));
  const start=rounding?roundness(p):p[j];
  let message=lower>lo && wanted<lower?'Minimum wall around the grip.':'';
  for(let v=end;;v+=Math.sign(start-end)) {
    const next=p.slice();
    if(rounding) {
      next.fill(v,9,12);
      for(let k=0;k<6;k++) next[k]=Math.max(p[k],spanMin(next,k,c));
    } else next[j]=v;
    if(next.every((x,k)=>x===p[k])) return {values:p,message};
    const reason=obstacle(next,c);
    if(!reason) {
      if(rounding && next.slice(0,6).some((n,i)=>n>p[i])) message='Widened to preserve the grip wall.';
      return {values:next,message};
    }
    message=reason;
    if(v===start) return {values:p,message};
  }
}
