// Pattern coordinates are local metres before skinning. The same finish works
// without UVs on the shared rig, the glove lofts and both baseball meshes.
const common=/* glsl */`
varying vec3 vParkLocal;
float parkNoise(vec2 p){
  vec2 cell=floor(p), f=fract(p);
  f=f*f*(3.0-2.0*f);
  vec4 q=vec4(0.0,1.0,157.0,158.0)+dot(cell,vec2(1.0,157.0));
  vec4 hash=fract(sin(mod(q,6283.0))*4375.71);
  return mix(mix(hash.x,hash.y,f.x),mix(hash.z,hash.w,f.x),f.y)-0.5;
}
float parkBand(float d,float halfWidth,float aa){
  return 1.0-smoothstep(max(0.0,halfWidth-aa),halfWidth+aa,abs(d));
}
`

const skin=/* glsl */`
  vec2 st=p.xy+p.z*vec2(.65,-.43);
  float pores=parkNoise(st*820.0);
  float flecks=parkNoise(st*185.0);
  float face=smoothstep(1.565,1.63,p.y)*smoothstep(.0,.055,p.z);
  float brow=smoothstep(1.674,1.724,p.y);
  float nose=1.0-smoothstep(.005,.027,abs(p.x));
  float sweat=face*max(brow,nose)*(.76+.24*flecks);
  float cheeks=face*(1.0-smoothstep(.02,.045,abs(p.y-1.653)))*(1.0-nose);
  diffuseColor.rgb*=vec3(1.0+.06*cheeks,1.0-.033*cheeks,1.0-.05*cheeks);
  diffuseColor.rgb*=1.0+fine*.10*pores+nearDetail*.054*flecks;
  roughnessFactor+=.085*fine*pores-.18*sweat-.07*nearDetail*flecks;
  relief=.000065*pores+.00009*flecks;
`
const hair=/* glsl */`
  float strand=(p.x*.82+p.z*.56+.004*sin(p.y*53.0))*480.0;
  float flow=parkNoise(vec2(strand,p.y*10.0));
  float locks=parkNoise(vec2(strand*.12,p.y*17.0));
  float edge=pow(1.0-clamp(dot(normal,normalize(vViewPosition)),0.0,1.0),3.0);
  diffuseColor.rgb*=.87+.46*nearDetail*locks+.60*fine*flow;
  diffuseColor.rgb+=vec3(.012,.009,.006)*edge;
  roughnessFactor+=.17*locks*nearDetail-.12*edge;
  relief=.00016*flow;
`
const weave=/* glsl */`
  vec2 yarn=(p.xy+p.z*vec2(.54,.38))*vec2(3100.0,3650.0);
  float knit=cos(yarn.x+.65*sin(.5*yarn.y))*sin(yarn.y);
  float thread=0.0;
  float panel=0.0;
`
const finishCloth=/* glsl */`
  float stitch=thread*(.70+.30*fine*cos(p.y*1440.0));
  diffuseColor.rgb*=1.0+.068*knit*fine-.18*panel+.18*stitch;
  diffuseColor.rgb+=vec3(.035,.032,.026)*stitch;
  roughnessFactor+=.055*knit*fine-.19*stitch;
  relief=.000045*knit;
`
// Follow the original print canvas's 0.62 m width, placket, collar and belt.
// Never overwrite the canvas or sample a team palette at a fixed UV.
const jersey=weave+/* glsl */`
  float x=abs(p.x);
  float frontSide=step(.0,p.z);
  float chest=frontSide*smoothstep(1.04,1.075,p.y)*(1.0-smoothstep(1.43,1.47,p.y));
  float collar=1.58-mix(.065,.116,frontSide)+x*.74;
  float arc=parkBand(p.y-collar,.009,aa)*(1.0-smoothstep(.105,.124,x));
  panel=nearDetail*max(arc,chest*parkBand(x-.012,.004,aa));
  thread=nearDetail*max(arc,chest*parkBand(x-.015,.0012,aa));
  thread=max(thread,nearDetail*parkBand(p.y-1.049,.0012,aa));
`+finishCloth
const pants=weave+/* glsl */`
  float outside=smoothstep(.118,.144,abs(p.x));
  float lineZ=mix(-.09,-.01,smoothstep(.2,.7,p.y));
  float hem=parkBand(p.y-.339,.0016,aa);
  float tape=abs(p.z-lineZ);
  panel=nearDetail*outside*parkBand(tape-.009,.0025,aa);
  thread=nearDetail*max(hem,outside*parkBand(tape-.008,.001,aa));
`+finishCloth
const baseball=/* glsl */`
  // A closed two-lobed seam on the unit sphere. Estimate angular distance
  // with its tangent gradient, so the thread width is stable near the turns.
  vec3 n=normalize(p);
  float seam=n.z+1.55*(n.x*n.x-n.y*n.y);
  vec3 grad=vec3(3.1*n.x,-3.1*n.y,1.0);
  float d=.037*seam/max(.25,length(grad-n*dot(n,grad)));
  float angle=atan(n.y,n.x+.000001);
  float row=cos(108.0*angle-abs(d)*1380.0);
  float closeUp=1.0-smoothstep(.00055,.0018,aa);
  float resolve=1.0-smoothstep(.002,.007,aa);
  float lacing=parkBand(d,.0022,aa)*mix(.61,smoothstep(-.24,.32,row),closeUp);
  float groove=parkBand(d,.00055,aa);
  float hide=parkNoise((p.xy+p.z*.68)*1050.0);
  diffuseColor.rgb*=vec3(.995,.965,.877)*(1.0+hide*.095*fine);
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.49,.014,.012),resolve*max(lacing,.66*groove));
  roughnessFactor-=.14*lacing*resolve;
  relief=.000055*hide+.00022*row*(1.0-smoothstep(.0018,.0025,abs(d)));
`
const leather=/* glsl */`
  vec2 st=p.xy+vec2(.55,-.62)*p.z;
  float pebble=parkNoise(st*550.0);
  float wear=parkNoise(st*49.0);
  diffuseColor.rgb*=1.06+nearDetail*.33*wear+fine*.26*pebble;
  roughnessFactor+=.17*nearDetail*wear+.12*fine*pebble;
  relief=.00023*pebble;
`
const wood=/* glsl */`
  float growth=p.x+.25*p.z+.0017*sin(17.0*p.y)+.0007*sin(41.0*p.y);
  float grain=sin(growth*1450.0+1.2*sin(growth*470.0));
  float fibre=parkNoise(vec2(growth*670.0,p.y*15.0));
  diffuseColor.rgb*=1.0+nearDetail*.08*sin(growth*420.0)+fine*(.095*grain+.22*fibre);
  roughnessFactor+=.07*grain*fine;
  relief=.000045*grain;
`
const wrap=/* glsl */`
  float phase=p.y*610.0+atan(p.z,p.x+.000001);
  float edge=pow(.5+.5*cos(phase),8.0);
  diffuseColor.rgb*=1.0-.38*edge*nearDetail;
  relief=-.00032*edge;
`
const patterns={skin,hair,jersey,pants,knit:weave+finishCloth,baseball,leather,wood,wrap}
export type SurfacePattern=keyof typeof patterns

// Add shallow relief using screen-space surface gradients, including on the
// mirrored mitt. Suppress frequencies smaller than the pixel footprint.
export function applyPattern(shader:{vertexShader:string;fragmentShader:string},pattern:SurfacePattern){
  const vertex='#include <begin_vertex>',fragment='#include <normal_fragment_maps>'
  if(!shader.vertexShader.includes(vertex)||!shader.fragmentShader.includes(fragment))throw new Error('Replay material hooks unavailable')
  shader.vertexShader='varying vec3 vParkLocal;\n'+shader.vertexShader.replace(vertex,vertex+'\n vParkLocal=position;')
  shader.fragmentShader=common+shader.fragmentShader.replace(fragment,fragment+/* glsl */`
  {
    vec3 p=vParkLocal;
    float aa=max(.00001,.55*max(length(dFdx(p)),length(dFdy(p))));
    float fine=1.0-smoothstep(.00045,.00165,aa);
    float nearDetail=1.0-smoothstep(.0025,.012,aa);
    float relief=0.0;
    ${patterns[pattern]}
    vec3 tx=dFdx(-vViewPosition),ty=dFdy(-vViewPosition);
    vec3 rx=cross(ty,normal),ry=cross(normal,tx);
    float det=dot(tx,rx);
    vec3 slope=(rx*dFdx(relief)+ry*dFdy(relief))*sign(det)/max(abs(det),1e-10);
    normal=normalize(normal-fine*clamp(slope,vec3(-.28),vec3(.28)));
    roughnessFactor=clamp(roughnessFactor,.24,.97);
  }
  `)
}
