import * as T from 'three'
import { FT_TO_METRES, MOUND_CENTER_Z, PARK_WALL, RUBBER_Y_FT } from './replayContract'

// Static field finishes, in metres. The two coordinate systems let the same
// dirt pattern span separate meshes while a seam can follow a rotated bag.
const common=/* glsl */`
varying vec3 vFieldPoint;
varying vec3 vFieldLocal;
float fieldHash(vec2 cell){
  vec3 q=fract(cell.xyx*vec3(.1031,.11369,.13787));
  q+=dot(q,q.yzx+19.19);
  return fract((q.x+q.y)*q.z);
}
float fieldNoise(vec2 st){
  vec2 i=floor(st), f=fract(st);
  f=f*f*(3.0-2.0*f);
  return mix(mix(fieldHash(i),fieldHash(i+vec2(1,0)),f.x),
             mix(fieldHash(i+vec2(0,1)),fieldHash(i+vec2(1,1)),f.x),f.y)-.5;
}
float fieldLine(float d,float radius,float aa){
  return (1.0-smoothstep(max(0.0,radius-aa),radius+aa,abs(d)))*min(1.0,radius/aa);
}
float fieldPatch(vec2 st,vec2 span){
  vec2 d=st/span;
  return 1.0-smoothstep(.12,1.0,dot(d,d));
}
`

const turf=/* glsl */`
  // Two alternating mower passes with softer cross cuts, anchored at home.
  vec2 lane=vec2(p.x-p.z,p.x+p.z)*.70710678;
  vec2 width=max(fwidth(lane),vec2(.001));
  vec2 phase=sin(lane*.65449847);
  vec2 cut=smoothstep(-.035-width*.48,.035+width*.48,phase)*2.0-1.0;
  cut*=1.0-smoothstep(vec2(1.1),vec2(4.8),width);
  float mowing=dot(cut,vec2(.095,.064));
  float broad=fieldNoise(p.xz*.54)+.45*fieldNoise(p.xz*3.6)*midFade;
  float tuft=fieldNoise(lane*vec2(54.,21.))*nearFade;
  float blade=fieldNoise(lane*vec2(310.,95.)+vec2(tuft*1.6,0.))*fineFade;
  float nap=dot(normalize(vViewPosition),normalize(mat3(viewMatrix)*vec3(.707,0.,-.707)));
  diffuseColor.rgb*=1.0+mowing+.055*cut.x*nap+.13*broad+.25*tuft+.34*blade;
  diffuseColor.rgb+=vec3(.012,.008,.001)*broad;
  roughnessFactor-=.035*cut.x+.045*tuft;
  relief=.0009*tuft+.00028*blade;
`

const clay=/* glsl */`
  float mottling=fieldNoise(p.xz*1.46);
  float clods=fieldNoise(p.xz*24.0)*nearFade;
  float grit=fieldNoise(p.xz*178.0)*fineFade;
  float wear=0.0;
  float chalk=0.0;
  vec2 diamond=vec2(abs(p.x),-p.z);
  float ft=${FT_TO_METRES};
  float bag=90.0*ft*.70710678;
  float lane=(diamond.x-diamond.y)*.70710678;
  float along=(diamond.x+diamond.y)*.70710678;
`
const clayFinish=/* glsl */`
  wear=clamp(wear*(.88+.45*clods+.36*mottling),0.0,1.0);
  float furrow=fieldNoise(vec2(p.x*24.,p.z*3.))*nearFade;
  diffuseColor.rgb*=1.0+.14*mottling*midFade+.23*clods+.46*grit+.17*furrow*wear;
  diffuseColor.rgb*=mix(vec3(1),vec3(.78,.68,.65),wear);
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.89,.84,.69),chalk*clamp(.94+.37*grit-.38*wear,0.0,1.0));
  roughnessFactor+=.08*grit-.10*wear;
  relief=.0016*clods+.00065*grit+.0012*wear*furrow;
`
const lines=/* glsl */`
  // Preserve the calibrated line primitives. Give their centre lines
  // a feathered chalk footprint at close range.
  chalk=fieldLine(lane+.009*clods,.033,max(.001,.5*fwidth(lane)))*smoothstep(.41,.51,along);
`
const home=clay+lines+/* glsl */`
  vec2 boxCentre=vec2(17./24.+.5+2.,17./24.)*ft;
  vec2 edge=abs(diamond-boxCentre)-vec2(2.,3.)*ft;
  float boundary=max(edge.x,edge.y);
  chalk=max(chalk,fieldLine(boundary+.012*clods,.031,max(.001,.5*fwidth(boundary))));
  vec2 stance=diamond-boxCentre;
  wear=fieldPatch(vec2(stance.x,abs(stance.y)-.36),vec2(.45,.33));
  wear+=.7*fieldPatch(vec2(p.x,p.z-1.18),vec2(.66,.52));
`+clayFinish
const infield=clay+lines+/* glsl */`
  float turn=min(length(diamond-vec2(bag)),length(diamond-vec2(0.,2.*bag)));
  float advance=(diamond.x+diamond.y-2.*bag)*.70710678;
  wear=.45*fieldPatch(vec2(lane,0.),vec2(.75,1.))*(1.-smoothstep(27.,29.,along));
  wear+=.34*fieldPatch(vec2(advance,0.),vec2(1.14,1.))*(1.-smoothstep(bag,bag+1.,diamond.x));
  wear+=.64*(1.-smoothstep(.23,1.65,turn));
`+clayFinish
const mound=clay+/* glsl */`
  vec2 fromRubber=p.xz+vec2(0.,${RUBBER_Y_FT*FT_TO_METRES});
  float plant=fieldPatch(fromRubber-vec2(0.,1.58),vec2(.49,.62));
  float push=fieldPatch(fromRubber-vec2(0.,.20),vec2(.56,.35));
  float drag=fieldPatch(vec2(abs(fromRubber.x)-.18,fromRubber.y-.88),vec2(.15,.91));
  wear=push+.89*plant+.44*drag;
  float ring=length(p.xz-vec2(0.,${MOUND_CENTER_Z}));
  diffuseColor.rgb*=1.0+.045*sin(ring*42.)*smoothstep(1.85,2.65,ring)*nearFade;
`+clayFinish
const track=clay+/* glsl */`
  float toWall=5.*(1.-vFieldLocal.y);
  diffuseColor.rgb*=.63+.37*smoothstep(0.,.85,toWall);
  wear=.25*fieldLine(toWall-2.9,.46,aa);
`+clayFinish

const rubber=/* glsl */`
  float dust=fieldNoise(p.xz*21.)*nearFade;
  float grain=fieldNoise(p.xz*254.)*fineFade;
  diffuseColor.rgb*=1.+.17*grain+.14*dust;
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.42,.215,.096),smoothstep(.12,.53,dust+.29*grain)*.51);
  relief=.00034*grain;
`
const base=rubber+/* glsl */`
  vec2 q=abs(vFieldLocal.xz);
  float rim=.2285-max(q.x,q.y);
  float top=smoothstep(.036,.045,vFieldLocal.y);
  float piping=fieldLine(rim-.022,.003,aa)*top;
  float rib=cos(415.*(q.x+q.y))*cos(415.*(q.x-q.y))*nearFade;
  diffuseColor.rgb*=.78+.22*top+.055*rib-.32*piping-.14*(1.-smoothstep(.0,.018,rim));
  relief+=.00037*rib-.0014*piping;
`

// One stepped-seating instance covers a row section. Subdivide on its
// local faces so seat dividers stop at the aisles on both decks.
const seating=/* glsl */`
  vec3 q=vFieldLocal;
  float seat=(q.x+.5)*12.;
  float footprint=max(.001,fwidth(seat));
  float detail=1.-smoothstep(.25,1.,footprint);
  float dx=abs(fract(seat)-.5);
  float top=smoothstep(.48,.5,q.y);
  float back=smoothstep(-.48,.34,q.z);
  float shoulder=smoothstep(.29,.49,dx);
  float groove=smoothstep(.417,.49,dx);
  float lip=fieldLine(q.y-.365,.046,aa/.45)*(1.-top);
  float rest=fieldLine(dx-.45,.04,footprint)*top;
  float level=.62+.38*smoothstep(-.48,.2,q.y);
  diffuseColor.rgb*=level*(1.-.36*top*back);
  diffuseColor.rgb*=1.+detail*(.19*lip-.14*shoulder-.49*groove+.31*rest+.053*cos(seat*6.2831853));
  roughnessFactor-=detail*(.1*lip+.12*rest);
`
const pads=/* glsl */`
  float az=atan(vFieldLocal.x,vFieldLocal.z);
  float bay=az*(224./6.283185307);
  float cell=abs(fract(bay+.5)-.5);
  float width=${PARK_WALL.radius}.0*6.283185307/224.;
  float seam=fieldLine(cell*width,.018,aa);
  float roundOver=1.-smoothstep(.0,.078,cell*width);
  float rim=fieldLine(vFieldLocal.y-3.21,.015,aa);
  float vinyl=fieldNoise(vec2(bay*165.,p.y*74.))*nearFade;
  float sunFade=smoothstep(.03,2.96,vFieldLocal.y);
  diffuseColor.rgb*=.64+.41*sunFade+.14*vinyl-.34*seam-.15*roundOver-.20*rim;
  roughnessFactor+=.10*vinyl+.11*seam;
  relief=-.007*roundOver-.002*rim+.00035*vinyl;
`
const trim=/* glsl */`
  float panel=atan(vFieldLocal.x,vFieldLocal.z)*(64./6.283185307);
  float joint=fieldLine(abs(fract(panel+.5)-.5)*7.,.024,aa);
  float edge=fieldLine(vFieldLocal.y-10.49,.034,aa)+fieldLine(vFieldLocal.y-10.04,.023,aa)+fieldLine(vFieldLocal.y-3.44,.017,aa);
  diffuseColor.rgb*=1.-.35*joint+.21*edge;
  relief=-.003*joint;
`
const concourse=/* glsl */`
  float shadow=1.-smoothstep(0.,1.2,abs(vFieldLocal.y-9.75));
  float concrete=fieldNoise(vec2(vFieldLocal.x+vFieldLocal.z,p.y)*4.)*midFade;
  diffuseColor.rgb*=1.-.49*shadow+.11*concrete;
`
// Keep the original canvas, lettering, raycast target and non-lit shader.
const display=/* glsl */`
  vec2 st=vFieldLocal.xy;
  vec2 cell=st*14.;
  float leds=1.-smoothstep(.21,.65,max(fwidth(cell.x),fwidth(cell.y)));
  float diode=1.-smoothstep(.23,.49,length(fract(cell)-.5));
  float frame=min(11.75-abs(st.x),5.75-abs(st.y));
  float glass=smoothstep(-4.,5.75,st.y);
  diffuseColor.rgb*=1.+leds*(diode-.43)*.24;
  diffuseColor.rgb+=glass*vec3(.004,.009,.014);
  diffuseColor.rgb*=.53+.47*smoothstep(.02,.23,frame);
`
const finishes={
  turf,home,infield,mound,track,base,rubber,seating,pads,trim,concourse,display,
}
type Pattern=keyof typeof finishes
const palette:Record<string,[Pattern,number?,number?]>={
  ground:['turf',0x397443,.94],
  dirt:['home',0xad714b,.92],'base-path':['infield',0xad714b,.92],'infield-dirt':['infield',0xad714b,.92],
  mound:['mound',0xab6c45,.91],'warning-track':['track',0x975f44,.96],
  base:['base',0xf4ebd8,.78],'home-plate':['rubber',0xf2ecda,.82],'pitching-rubber':['rubber',0xede8d8,.83],
  'stepped-seating':['seating',0xffffff,.78],concourse:['concourse',0x223d50,.95],
  'padded-wall':['pads',0x11484b,.59],'wall-cap':['trim',0xf5b64b,.46],
  'deck-fascia':['trim',0x25627a,.54],'roof-edge':['trim',0x9dabb3,.49],
  'stadium-schedule':['display'],
}

function surface(shader:{vertexShader:string;fragmentShader:string},pattern:Pattern){
  const vertex='#include <begin_vertex>'
  const fragment=pattern==='display'?'#include <map_fragment>':'#include <normal_fragment_maps>'
  if(!shader.vertexShader.includes(vertex)||!shader.fragmentShader.includes(fragment))throw new Error('Field shader hooks unavailable')
  shader.vertexShader='varying vec3 vFieldPoint;\nvarying vec3 vFieldLocal;\n'+shader.vertexShader.replace(vertex,vertex+/* glsl */`
    vFieldLocal=position;
    ${pattern==='track'?'vFieldLocal.y=uv.y;':['pads','concourse','trim'].includes(pattern)?'vFieldLocal.y=uv.x;':''}
    vec4 fieldVertex=vec4(position,1.);
    #ifdef USE_INSTANCING
      fieldVertex=instanceMatrix*fieldVertex;
    #endif
    vFieldPoint=(modelMatrix*fieldVertex).xyz;
  `)
  const finish=pattern==='display'?'':/* glsl */`
    vec3 tx=dFdx(-vViewPosition),ty=dFdy(-vViewPosition);
    vec3 rx=cross(ty,normal),ry=cross(normal,tx);
    float det=dot(tx,rx);
    vec3 slope=(rx*dFdx(relief)+ry*dFdy(relief))*sign(det)/max(abs(det),1e-10);
    normal=normalize(normal-clamp(slope,vec3(-.23),vec3(.23)));
    roughnessFactor=clamp(roughnessFactor,.32,.99);
  `
  shader.fragmentShader=common+shader.fragmentShader.replace(fragment,fragment+/* glsl */`
  {
    vec3 p=vFieldPoint;
    float aa=max(.00001,.5*max(length(dFdx(p)),length(dFdy(p))));
    float midFade=1.-smoothstep(.055,.22,aa);
    float nearFade=1.-smoothstep(.006,.026,aa);
    float fineFade=1.-smoothstep(.001,.0038,aa);
    float relief=0.;
    ${finishes[pattern]}
    ${finish}
  }
  `)
}

export function createFieldMaterials(field:T.Group,board?:T.Mesh|null){
  const changes:((enabled:boolean)=>void)[]=[]
  const stripes=field.getObjectByName('mowing-stripes')
  const originalStripes=stripes?.visible
  function register(node:T.Object3D){
    const entry=palette[node.name]
    if(!entry || !(node instanceof T.Mesh))return
    const mat=node.material
    if(!(mat instanceof T.MeshStandardMaterial || mat instanceof T.MeshBasicMaterial))return
    const [pattern,color,roughness]=entry
    const previous={onBeforeCompile:mat.onBeforeCompile,customProgramCacheKey:mat.customProgramCacheKey}
    const tint=mat.color.clone()
    const originalRoughness=mat instanceof T.MeshStandardMaterial?mat.roughness:undefined
    const key=mat.customProgramCacheKey()+'|park-field-v1:'+pattern
    changes.push(enabled=>{
      if(enabled){
        if(color!==undefined)mat.color.setHex(color)
        if(mat instanceof T.MeshStandardMaterial && roughness!==undefined)mat.roughness=roughness
        mat.onBeforeCompile=(shader,renderer)=>{
          previous.onBeforeCompile.call(mat,shader,renderer)
          surface(shader,pattern)
        }
        mat.customProgramCacheKey=()=>key
      }else{
        mat.color.copy(tint)
        if(mat instanceof T.MeshStandardMaterial && originalRoughness!==undefined)mat.roughness=originalRoughness
        Object.assign(mat,previous)
      }
      mat.needsUpdate=true
    })
  }
  field.traverse(register)
  if(board && !field.getObjectById(board.id))register(board)
  let active=false
  return (enabled:boolean)=>{
    if(active===enabled)return
    active=enabled
    // The new grass already includes its own stripes. Do not shade a second
    // layer on top of them or leave the old rectangles at grazing angles.
    if(stripes)stripes.visible=!enabled && !!originalStripes
    for(const apply of changes)apply(enabled)
  }
}
