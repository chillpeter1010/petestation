import { Bone, MathUtils, Matrix4, Object3D, Quaternion, SkinnedMesh, Vector3 } from 'three'
import type { makeParkPitcher } from './parkPitcher'
import { DELIVERY_LEAD_SECONDS, FT_TO_METRES, RUBBER_Y_FT, moundSurface, worldPoint, type Replay3DInput } from './replayContract'

type Actor = ReturnType<typeof makeParkPitcher>
type Side = 'l' | 'r'
const X = new Vector3(1,0,0), Y = new Vector3(0,1,0), Z = new Vector3(0,0,1)
const V = (x:number,y:number,z:number) => new Vector3(x,y,z)
const rotation = (axis:Vector3, radians:number) => new Quaternion().setFromAxisAngle(axis,radians)
const at = (o:Object3D) => o.getWorldPosition(new Vector3())
const orientation = (o:Object3D) => o.getWorldQuaternion(new Quaternion())
const plateZ = -RUBBER_Y_FT*FT_TO_METRES
const { clamp, smoothstep, lerp } = MathUtils
const ramp = (t:number,start:number,end:number) => smoothstep(t,start,end)
const ease = (t:number,a:number,b:number,c:number) => ramp(t,a,b)*(1-ramp(t,b,c))

// World coordinates are metres. In the bind pose +Z is forward, +X is anatomical left.
// Both limbs have the same two-link solve. A fixed bend plane keeps the knee/elbow
// from choosing the opposite branch when scrubbing backwards.
function basis(direction:Vector3, normal:Vector3) {
  const y=direction.clone().normalize()
  const x=normal.clone().addScaledVector(y,-normal.dot(y)).normalize()
  const z=x.clone().cross(y)
  return new Quaternion().setFromRotationMatrix(new Matrix4().makeBasis(x,y,z))
}

export function rotateWorld(bone:Bone, q:Quaternion) {
  bone.quaternion.copy(orientation(bone.parent!).invert().multiply(q))
  bone.updateWorldMatrix(false,false)
}

export function chain(a:Bone,b:Bone,c:Bone,leg:boolean) {
  const start=at(a), middle=at(b), end=at(c)
  const upper=middle.clone().sub(start), lower=end.clone().sub(middle)
  const l1=upper.length(), forearm=lower.length()
  const bindA=basis(upper,X).invert().multiply(orientation(a))
  const bindB=basis(lower,X).invert().multiply(orientation(b))
  const solve=(target:Vector3,pole:Vector3,scale:number,offset?:Vector3)=>{
    // Resolve the lateral offset of the ball in the palm as well as the reach.
    const endpoint=V(0,forearm,0)
    if(offset)endpoint.add(offset)
    const l2=endpoint.length()
    const origin=at(a), axis=target.clone().sub(origin)
    const distance=clamp(axis.length()/scale,Math.abs(l1-l2)+.005,l1+l2-.002)
    axis.normalize()
    const bend=pole.clone().addScaledVector(axis,-pole.dot(axis)).normalize()
    if (bend.lengthSq()<.5) bend.crossVectors(axis,X).normalize()
    const forward=(l1*l1-l2*l2+distance*distance)/(2*distance)
    const first=bend.clone().multiplyScalar(Math.sqrt(Math.max(0,l1*l1-forward*forward))).addScaledVector(axis,forward)
    const second=axis.clone().multiplyScalar(distance).sub(first)
    const normal=leg?bend.cross(axis):axis.clone().cross(bend)
    rotateWorld(a,basis(first,normal).multiply(bindA))
    const frame=basis(second,normal)
    if(offset)frame.multiply(new Quaternion().setFromUnitVectors(endpoint.normalize(),Y))
    rotateWorld(b,frame.clone().multiply(bindB))
    return frame
  }
  return { solve, reach:l1+forearm }
}

export function deliveryHeight(value?:number|null) {
  return value != null && Number.isFinite(value) && value>=1.4 && value<=2.35 ? value : null
}


// Fit a three-finger grip to a constant 37 mm radius even when the player
// changes height. Each link ends on a ring around the ball, in wrist space.
export function createGrip(actor:Pick<Actor,'bones'>,side:Side) {
  const sign=side==='l'?1:-1
  const fingers=['index','middle','thumb','ring','pinky'].map(name=>{
    const segments=[1,2,3].map(i=>{
      const bone=actor.bones.get(name+'_0'+i+'_'+side)!
      const tip=bone.children.find(o=>o instanceof Bone)!
      return {bone,length:tip.position.length(),loose:bone.quaternion.clone(),held:new Quaternion()}
    })
    return {name,segments}
  })
  let fitted=0
  return (amount:number,scale:number)=>{
    if(fitted!==scale){
      const cx=.022+.037/scale, cy=.116
      for(const {name,segments} of fingers){
        const thumb=name==='thumb'
        const parent=new Quaternion()
        const start=segments[0].bone.position
        let x=sign*start.x-cx,y=start.y-cy,z=start.z-.027
        segments.forEach(({length,loose,held},i)=>{
          let direction:Vector3
          if(name==='ring'||name==='pinky'){
            // Fold away from the ball toward the heel of the hand.
            const curl=[.47,1.39,2.19][i]+(name==='pinky'?.14:0)
            direction=V(sign*Math.sin(curl),Math.cos(curl),-.16).normalize()
          }else{
            const nextZ=thumb?z*.55:z
            const radius=[.050,.047,.043][i]/scale
            const r2=radius*radius-nextZ*nextZ
            const step2=length*length-(nextZ-z)**2
            const d=Math.hypot(x,y)
            const delta=Math.acos(clamp((d*d+r2-step2)/(2*d*Math.sqrt(r2)),-1,1))
            const theta=Math.atan2(y,x)+(thumb?delta:-delta)
            const nx=Math.sqrt(r2)*Math.cos(theta),ny=Math.sqrt(r2)*Math.sin(theta)
            direction=V(sign*(nx-x),ny-y,nextZ-z).normalize()
            x+=sign*length*direction.x
            y+=length*direction.y
            z+=length*direction.z
          }
          direction.applyQuaternion(parent.clone().invert())
          held.setFromUnitVectors(Y.clone().applyQuaternion(loose),direction).multiply(loose)
          parent.multiply(held)
        })
      }
      fitted=scale
    }
    for(const {segments} of fingers)for(const {bone,loose,held} of segments){
      bone.quaternion.copy(loose).slerp(held,amount)
    }
  }
}

// Both field throws and pitches orient the palm relative to the forearm.
export function throwingArm(shoulder:Bone,elbow:Bone,hand:Bone){
  const handRest=orientation(hand)
  const direction=at(hand).sub(at(elbow)).normalize()
  const neutral=new Quaternion().setFromUnitVectors(Y.clone().applyQuaternion(handRest),direction).multiply(handRest)
  const palmBind=basis(direction,X).invert().multiply(neutral)
  const arm=chain(shoulder,elbow,hand,false)
  function reach(target:Vector3,pole:Vector3,scale:number,socket:Vector3,bend:number,roll:number){
    const handFrame=rotation(X,bend).multiply(rotation(Y,roll)).multiply(palmBind)
    const offset=socket.clone().applyQuaternion(handFrame)
    const frame=arm.solve(target,pole,scale,offset)
    rotateWorld(hand,frame.multiply(handFrame))
  }
  return {arm,reach}
}

export function createPitchDelivery(actor:Actor) {
  const {root,model,bones,releaseSockets}=actor
  const bone=(name:string)=>bones.get(name)!
  const pelvis=bone('pelvis'), head=bone('Head')
  const {ball,glove}=actor
  const grip={l:createGrip(actor,'l'),r:createGrip(actor,'r')}
  const sides=['r','l'] as const
  const spine=['spine_01','spine_02','spine_03'].map(bone)
  const bind=new Map([...bones.values()].map(b=>[b,orientation(b)]))
  const limb=(s:Side)=>{
    const hip=bone('thigh_'+s), foot=bone('foot_'+s), hand=bone('hand_'+s)
    const shoulder=bone('upperarm_'+s), elbow=bone('lowerarm_'+s)
    const {arm,reach}=throwingArm(shoulder,elbow,hand)
    // Keep the shoe contact patch in bind-space metres relative to the ankle.
    const sole:Vector3[]=[]
    const ankle=at(foot)
    model.traverse(obj=>{
      if(!(obj instanceof SkinnedMesh) ||
         !(obj.name==='cleat-outsole-'+s || obj.name.startsWith('cleat-stud-'+s+'-')))return
      for(let i=0;i<obj.geometry.attributes.position.count;i++){
        const vertex=obj.localToWorld(obj.getVertexPosition(i,new Vector3())).sub(ankle)
        if(vertex.y<-.075)sole.push(vertex)
      }
    })
    if(!sole.length)sole.push(V(0,-ankle.y,0))
    return {
      hip,foot,hand,shoulder,sole,reach,
      leg:chain(hip,bone('calf_'+s),foot,true),
      arm
    }
  }
  const limbs={r:limb('r'),l:limb('l')}
  const apply=(b:Bone,q:Quaternion)=>rotateWorld(b,q.clone().multiply(bind.get(b)!))

  // Fit the generic stance once at release, independent of playback order.
  // With a short extension the neutral shoulder can land almost on the ball.
  // Leave room for the forearm by moving the body, never the recorded XYZ.
  let lastFit='', stance=V(0,0,0)
  function pose(input:Replay3DInput,time:number){
    const {x_ft,y_ft,z_ft}=input.points[0]
    const id=input.pitcherActor
    const key=[id?.hand,id?.heightM,input.armAngleDeg,x_ft,y_ft,z_ft].join('|')
    if(lastFit!==key){
      const neutral=solve(input,0,V(0,0,0))
      const delta=neutral.source.clone().sub(at(limbs[neutral.rear].shoulder)).divideScalar(root.scale.x)
      const side=neutral.rear==='l'?1:-1
      const angle=MathUtils.degToRad(neutral.slot)
      const amount=1-ramp(delta.length(),.38,.57)
      const drop=clamp(.45*Math.sin(angle)-delta.y,0,.09)*amount
      const vertical=delta.y+drop
      // The front leg can lower the hips further as the torso shifts back.
      // Leave reach in reserve for a high slot.
      const reach=.58-.06*ramp(vertical,.20,.40)
      const lateral=Math.min(.50*Math.cos(angle),Math.sqrt(Math.max(0,reach**2-vertical**2-Math.max(.30,delta.z)**2)))
      const across=clamp(lateral-side*delta.x,0,.33)*amount
      const depth=Math.sqrt(Math.max(0,reach**2-vertical**2-(side*delta.x+across)**2))
      stance.set(-side*across,-drop,-clamp(depth-delta.z,0,.32)*amount)
      lastFit=key
    }
    return solve(input,time,stance)
  }

  function solve(input:Replay3DInput,time:number,fit:Vector3){
    const identity=input.pitcherActor
    const left=identity?.hand==='L', sign=left?-1:1
    const rear:Side=left?'l':'r', lead:Side=left?'r':'l'
    const height=deliveryHeight(identity?.heightM)??1.83
    const scale=height/actor.baseHeight
    root.scale.setScalar(scale)
    root.position.set(0,0,plateZ)
    root.updateMatrixWorld(true)
    const source=new Vector3(...worldPoint(input.points[0]))
    // An authored timing template, not video-derived landmarks or measured stride.
    const d=clamp(1+time/DELIVERY_LEAD_SECONDS,0,1)
    const lift=ease(d,.055,.35,.81)
    const gather=ramp(d,0,.31), stride=ramp(d,.36,.81)
    const drive=ramp(d,.405,1), open=ramp(d,.55,.94)
    const coil=gather*(1-ramp(d,.355,.73))
    const turn=ramp(d,.725,1), follow=ramp(time,0,.24), settle=ramp(time,.23,.76)
    const trail=ramp(d,.675,1)
    const strideM=height*.85
    const footYaw=-sign*Math.PI/2
    const hips=footYaw*(1-open)+sign*(-.085*coil+.25*open+.54*follow-.62*settle)
    const load=ease(time,-.55,-.25,0)
    const chest=footYaw*(1-turn)+sign*(-.24*coil-.10*load+.39*turn+.20*follow-.41*settle)
    const lane=-sign*.145
    const pivot=.25*FT_TO_METRES+.081*scale
    const plant=V(lane+sign*.085*scale,0,plateZ+strideM)
    const frontX=lane+sign*scale*(.06-.38*lift+.025*stride)
    const frontZ=plateZ+lerp(.37*scale,strideM,stride)-.215*scale*lift
    const rearZ=plateZ+pivot+scale*(.68*trail+.14*follow+.625*settle)
    const rearX=lane+sign*scale*(.04-.135*trail-.305*follow-.125*settle)
    const rearPitch=1.03*trail+.34*follow-1.37*settle
    const rearYaw=footYaw*(1-.87*trail)+sign*(.49*follow-.43*settle)
    const leadYaw=footYaw*(1-ramp(d,.405,.795))-sign*.085*stride
    const grade=Math.atan2(moundSurface(plant.x,plant.z-.075)-moundSurface(plant.x,plant.z+.075),.15)
    const frontPitch=grade*stride+.58*lift
    function footTarget(s:Side,x:number,z:number,yaw:number,pitch:number,extra:number) {
      const turn=rotation(Y,yaw).multiply(rotation(X,pitch))
      const offset=new Vector3()
      let support=-Infinity
      for(const point of limbs[s].sole){
        offset.copy(point).applyQuaternion(turn).multiplyScalar(scale)
        support=Math.max(support,moundSurface(x+offset.x,z+offset.z)-offset.y)
      }
      return V(x,support+scale*extra,z)
    }
    const frontFoot=footTarget(lead,frontX,frontZ,leadYaw,frontPitch,.365*lift)
    const rearFoot=footTarget(rear,rearX,rearZ,rearYaw,rearPitch,.72*ease(time,0,.24,.76))
    const transfer=drive*(1-follow)
    // Share the shift between the hips and trunk, keeping both feet fixed.
    const pelvisX=lane+scale*(sign*(.045-.078*gather+.08*drive-.19*settle)+.64*fit.x*transfer)
    const pelvisZ=plateZ+scale*(.24-.195*gather+1.305*drive+.23*follow-.105*settle+fit.z*transfer)
    // Share the forward fold with the pelvis once the rear foot unloads.
    const fold=follow*(1-settle)
    const hipTurn=rotation(X,.37*fold).multiply(rotation(Y,hips))
    apply(pelvis,hipTurn)
    const origin=at(pelvis)
    let pelvisY=moundSurface(pelvisX,pelvisZ)+scale*(.91+.032*lift-.135*ease(d,.365,.745,1)-.08*follow+.058*settle+fit.y*transfer)
    for(const side of sides){
      const limb=limbs[side], foot=side===lead?frontFoot:rearFoot
      const hip=at(limb.hip).sub(origin)
      const horizontal=Math.hypot(pelvisX+hip.x-foot.x,pelvisZ+hip.z-foot.z)
      const reach=(limb.leg.reach-.01)*scale
      const limit=foot.y-hip.y+Math.sqrt(Math.max(0,reach*reach-horizontal*horizontal))
      // Smooth minimum prevents the planted knee snapping into full extension.
      pelvisY-=Math.log1p(Math.exp((pelvisY-limit)*50))/50
    }
    pelvis.position.copy(pelvis.parent!.worldToLocal(V(pelvisX,pelvisY,pelvisZ)))
    pelvis.updateWorldMatrix(false,false)
    for(const side of sides){
      const front=side===lead, yaw=front?leadYaw:rearYaw, pitch=front?frontPitch:rearPitch
      const knee=Z.clone().applyAxisAngle(Y,yaw*.69+hips*.31)
      if(!front)knee.lerp(V(-sign*.2,-1,.35),follow*(1-settle))
      limbs[side].leg.solve(front?frontFoot:rearFoot,knee,scale)
      apply(limbs[side].foot,rotation(Y,yaw).multiply(rotation(X,pitch)))
    }
    // Turn the pelvis before the thorax. Vary lateral lean with the observed slot
    // when present, leaving the legs independent of the recorded release.
    const angle=input.armAngleDeg
    const slot=angle!=null && Number.isFinite(angle)?clamp(angle,-15,90):42
    const lean=.075-.16*coil+.11*drive+.34*turn+.50*follow-.88*settle
    const tilt=-sign*(.12+.004*slot)*turn*(1-.34*follow-.66*settle)-.9*fit.x*turn*(1-follow)
    for(let i=0;i<spine.length;i++){
      const u=(i+1)/spine.length
      // Hinge from the hips after release instead of bending only the upper back.
      const hinge=lerp(u,1,.64*fold)
      apply(spine[i],rotation(Z,tilt*u).multiply(rotation(X,lean*hinge)).multiply(rotation(Y,lerp(hips,chest,u))))
    }
    const guide=limbs[lead], arm=limbs[rear]
    const separate=ramp(d,.335,.635), retract=ramp(d,.735,.99)
    // Let the glove shoulder reach, then depress as the elbow comes in.
    // Apply a bind-relative clavicle pose on both sides on every seek.
    const collar=bone('clavicle_'+lead)
    const thorax=orientation(spine[2]).multiply(bind.get(spine[2])!.clone().invert())
    const reachOut=separate*(1-retract)
    const lowerShoulder=retract*(1-settle)
    apply(bone('clavicle_'+rear),thorax.clone().multiply(rotation(Y,-sign*.16*load))
      .multiply(rotation(Z,-sign*.08*load)))
    apply(collar,thorax.multiply(rotation(Y,-sign*.16*reachOut))
      .multiply(rotation(Z,sign*(.075*reachOut-.12*lowerShoulder))))
    // A bounded adjustment about the lower spine can bring the throwing
    // shoulder closer to the recorded release. It cannot move either foot.
    const adjust=ramp(d,.87,1)*(1-ramp(time,0,.24))
    if(adjust>0){
      const pivot=at(spine[0]), arm=limbs[rear]
      const from=at(arm.shoulder).sub(pivot), to=source.clone().sub(pivot)
      const reach=(arm.arm.reach+.095)*scale
      const a=from.length(), b=to.length()
      if(b>1e-5 && from.distanceTo(to)>reach){
        const limit=Math.acos(clamp((a*a+b*b-reach*reach)/(2*a*b),-1,1))
        const angle=clamp(from.angleTo(to)-limit,0,.45)
        const axis=from.cross(to)
        if(axis.lengthSq()>1e-8){
          const change=rotation(axis.normalize(),angle*adjust)
          rotateWorld(spine[0],change.multiply(orientation(spine[0])))
        }
      }
    }
    apply(head,rotation(X,.08+.22*follow-.21*settle).multiply(rotation(Y,.28*chest)))
    const cock=ramp(d,.515,.835)
    // Rotate fastest at release. A smoothstep here stalls the hand at t=0.
    const windupFraction=.235, arcHeight=.32
    const phase=clamp(1+time/(windupFraction*DELIVERY_LEAD_SECONDS),0,1)
    const accelerate=phase**3
    const chestPoint=at(spine[2])
    const set=V(.016*sign,.095+.105*lift,.38).applyAxisAngle(Y,chest).multiplyScalar(scale).add(chestPoint)
    const gloveOffset=V(-sign*.125,.065,.57+.065*stride).multiplyScalar(scale).add(chestPoint)
    // Keep the pocket close to the ribs, then clear the lead knee on follow-through.
    const tuck=V(sign*(-.055+.135*follow),-.225-.09*follow,.22-.13*follow)
      .applyAxisAngle(Y,chest).multiplyScalar(scale).add(at(guide.shoulder))
    const fielding=V(sign*.26,-.33,.24).multiplyScalar(scale).add(chestPoint)
    const gloveAim=set.clone().lerp(gloveOffset,separate).lerp(tuck,retract).lerp(fielding,settle)
    const gloveBend=.18+.13*lift-.25*separate+.33*turn-.18*settle
    // In the set position the chest faces sideways. Both elbows stay on
    // their own side of the ribcage until the hands separate.
    const glovePole=V(sign*.96,-1,.16).lerp(V(sign*(.46+.42*follow),-1,-.56),lowerShoulder).applyAxisAngle(Y,chest)
    guide.reach(gloveAim,glovePole,scale,V(sign*.061,.124,.014),gloveBend,-sign*.24)
    if(glove.parent!==guide.hand){
      guide.hand.add(glove)
      glove.rotation.y=sign*Math.PI/2
      glove.scale.x=-sign
    }

    const shoulder=at(arm.shoulder)
    const setBall=set.clone().add(V(-sign*.061,.006,.004).applyAxisAngle(Y,chest).multiplyScalar(scale))
    const swingBack=V(-sign*.19,-.385,-.35)
    const slotLift=Math.sin(slot*Math.PI/180)-Math.sin(42*Math.PI/180)
    const raised=V(-sign*(.365-.08*slotLift),.21+.16*slotLift,-.255)
    const out=source.clone().sub(shoulder)
    if(out.lengthSq()<1e-6)out.set(-sign*.5,.3,1)
    const forward=out.clone().normalize()
    const radius=clamp(out.length()/scale,.20,arm.arm.reach+.098)
    const approach=swingBack.clone().lerp(raised,cock)
    // A curved hand path keeps the ball outside the elbow during acceleration.
    const releaseArc=approach.clone().normalize().lerp(forward,accelerate)
    releaseArc.y+=arcHeight*Math.sin(Math.PI*accelerate)
    releaseArc.x-=sign*.24*Math.sin(Math.PI*cock)
    const desired=releaseArc.normalize().multiplyScalar(lerp(approach.length(),radius,ramp(phase,0,1)))
    const across=V(.30*sign,-.40,.24)
    const lower=V(-sign*.08,-.545,.16)
    const carry=ramp(time,0,.195)
    desired.lerp(across,carry).lerp(lower,settle)
    desired.z+=.24*Math.sin(Math.PI*carry)
    // Continue the release arc along its tangent, preserving the reach of
    // the follow-through so the two-link solve cannot snap into full extension.
    if(time>0 && time<.19){
      const tangent=approach.normalize().negate()
      tangent.y-=arcHeight*Math.PI
      tangent.addScaledVector(forward,-tangent.dot(forward)).multiplyScalar(radius)
      const reach=desired.length()
      const speed=3/(windupFraction*DELIVERY_LEAD_SECONDS)
      desired.addScaledVector(tangent,speed*time*(1-time/.19)**2).setLength(reach)
    }
    // Reach back during the stride before rotating the forearm up.
    // Use the same phase for the hand and elbow so lifting the hand
    // does not pull the elbow down toward the ribs.
    const cocking=ramp(time,-.57,-.42)*(1-ramp(time,-.15,-.01))
    const raise=ramp(time,-.43,-.24)
    const layback=ramp(time,-.265,-.12)
    const loaded=V(-sign*.205,-.13,-.505)
      .lerp(V(-sign*.16,.355+.05*slotLift,-.225),raise)
      .lerp(V(-sign*(.245-.055*slotLift),.218+.1*slotLift,-.235),layback)
    loaded.x-=sign*.16*Math.sin(Math.PI*raise)
    desired.lerp(loaded,cocking)
    const target=setBall.lerp(desired.multiplyScalar(scale).add(shoulder),separate)
    const elbow=V(-sign*.83,-1,.14).applyAxisAngle(Y,chest)
      .lerp(V(sign*.15,-.12,-1),separate)
      .lerp(V(-sign*.95,-.68+.3*slotLift,-.32),ramp(d,.56,.88))
      .lerp(V(-sign,.16,-.65),ramp(d,.81,.975)*(1-ramp(slot,20,60)))
      .lerp(V(-sign*.34,-.8,.08),carry)
      .lerp(V(0,-.1,-1),settle)
    const leadElbow=V(sign*.08,-.19,-1)
      .lerp(V(-sign*.48,-.03,-.88),raise)
      .lerp(V(-sign*.84,-.40,.60),layback)
    // Hold the upper arm along the shoulder line until the hand clears it.
    leadElbow.x+=sign*.085*ease(time,-.35,-.294,-.24)
    elbow.lerp(leadElbow,cocking)
    // Keep the bend plane away from the shoulder-to-ball axis as the
    // forearm comes through, especially for a low arm slot.
    const lowSlot=1-ramp(slot,20,40)
    const through=ease(time,-.145,-.06-.02*lowSlot,0)
    elbow.y-=(.20+.30*lowSlot)*through
    elbow.z-=(.12+.33*lowSlot)*through
    const wristAngle=.13-.37*cock+.24*accelerate+.29*carry-.25*settle
    const centre=releaseSockets[rear].position.set(-sign*(.022+.037/scale),.116,.027)
    arm.reach(target,elbow,scale,centre,wristAngle,sign*(.15-.36*separate+.68*cock-.74*carry))
    const socket=at(releaseSockets[rear])
    ball.visible=time<0
    ball.scale.setScalar(1/scale)
    ball.position.copy(model.worldToLocal(socket.clone()))
    // Grip follows the throwing side. Never rescale an arm to fit the ball.
    grip[rear](1-ramp(time,-.012,.073),scale)
    grip[lead](.15,scale)
    root.updateMatrixWorld(true)
    return {strideM,source,socket,plant,frontFoot,rearFoot,lead,rear,slot}
  }
  return {pose}
}
