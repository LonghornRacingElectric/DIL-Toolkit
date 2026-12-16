-- BobSim 2027, four independent contact patches and one gear.
-- Body, linkage, suspension, normal force, road contact and collision run in AC.
local ph=ac.accessCarPhysics()
local abs,max,min,sqrt,exp,atan,asin,tanh=math.abs,math.max,math.min,math.sqrt,math.exp,math.atan,math.asin,math.tanh
local pi=math.pi
local R=road.UNLOADED_RADIUS
local Jf,Jr=config.spins[1],config.spins[2]
local d=config.drive
local g=d.finalDriveRatio
local Jdrive=(config.motor_J+config.gear_J)*g*g
local total=Jdrive+2*Jr
local torqueVector=vec3(0,0,0)
local couplePoint,coupleForce=vec3(),vec3()
-- ac.addTorque changes hub dynamics but does not report that moment to the rack.
-- Two equal, opposite forces at +/- arm produce only the missing aligning
-- moment. Report it through AC's steering path, without an engine reaction.
local function frontMoment(i,w,n,m)
  local a=w.side
  local x,y,z=n.y*a.z-n.z*a.y,n.z*a.x-n.x*a.z,n.x*a.y-n.y*a.x
  local l=x*x+y*y+z*z
  if l<.001 then return end
  local arm=.18
  local k=arm/sqrt(l)
  x,y,z=x*k,y*k,z*k
  local s=m/(2*arm*arm)
  local cp,cf,c=couplePoint,coupleForce,w.position
  cf.x,cf.y,cf.z=(n.y*z-n.z*y)*s,(n.z*x-n.x*z)*s,(n.x*y-n.y*x)*s
  cp.x,cp.y,cp.z=c.x+x,c.y+y,c.z+z
  ac.addHubForce2(i,cp,cf,false,1)
  cp.x,cp.y,cp.z=c.x-x,c.y-y,c.z-z
  cf.x,cf.y,cf.z=-cf.x,-cf.y,-cf.z
  ac.addHubForce2(i,cp,cf,false,1)
end
local wheels={}
for i=0,3 do wheels[i]={u=0,v=0,right=(i%2==1)} end
local paired=true
local function clip(x,lim) return min(lim,max(-lim,x)) end
local function sign(v) return v>0 and 1 or v<0 and -1 or 0 end
local function prepare(i,dt,h)
  local w=ph.wheels[i]
  local e=wheels[i]
  local f=max(w.load,0)
  e.load=f; e.w=w.angularSpeed
  e.fx=0; e.fy=0; e.mz=0; e.k=0; e.alpha=0; e.blend=0
  e.rl=R-min(.025,f/road.VERTICAL_STIFFNESS)
  e.r=R
  -- Effective rolling loss in N, then N m at each solver's spin radius.
  -- Fade below 0.35 m/s of tread speed. No standstill or airborne preload.
  e.rrN=f>=.1 and config.crr*f*min(1,abs(e.w)*e.r/.35) or 0
  e.rr=e.rrN*(i<2 and e.rl or e.r)
  if f<.1 or dt<=0 then
    e.u=0; e.v=0; e.load=0
    return
  end
  -- The R20 road scale already belongs to the fit. Only allow a lower
  -- coefficient on surfaces such as grass. The calibration pad has grip = 1.
  local surface=ac.getCarWheelSurface(i)
  e.grip=surface and max(0,min(1,surface.grip)) or 1
  ph.controllerInputs[22+i]=e.grip
  local n,a,v=w.contactNormal,w.side,w.velocity
  local dot=clip(n.x*a.x+n.y*a.y+n.z*a.z,.999)
  local gamma=asin(dot)
  local inv=1/sqrt(1-dot*dot)
  local vx=((a.y*n.z-a.z*n.y)*v.x+(a.z*n.x-a.x*n.z)*v.y+(a.x*n.y-a.y*n.x)*v.z)*inv
  local vy=((a.x-n.x*dot)*v.x+(a.y-n.y*dot)*v.y+(a.z-n.z*dot)*v.z)*inv
  local ve=sqrt(vx*vx+.25)
  local sx,sy=r20.lengths(f,gamma)
  local avx=ve
  local avy=ve
  e.vx=vx;e.gamma=gamma; e.sx=sx; e.avx=avx
  e.qx=1-exp(-h*avx/max(.0001,sx))
  local v0=e.v
  local vs=-sy*vy/avy
  e.v=vs+(v0-vs)*exp(-dt*avy/max(.0001,sy))
  e.alpha=clip(atan(.5*(e.v+v0)/sy),1.2)
  e.blend=min(1,sqrt(vx*vx+vy*vy)/config.slow_speed)
end
local function patch(e)
  if e.load<=0 then return 0 end
  e.u=e.u+(e.sx*(e.r*e.w-e.vx)/e.avx-e.u)*e.qx
  -- A stationary burnout must not store metres of tread deflection.
  -- Below 2 m/s bound memory at the fully sliding threshold. Once
  -- gross sliding reverses, release stale shear instead of using it
  -- to drive a stopped wheel backwards. Leave in-fit transients alone.
  if abs(e.vx)<2 then
    local limit=e.sx*(e.u>=0 and road.KPUMAX or -road.KPUMIN)
    if abs(e.u)>limit and e.u*(e.r*e.w-e.vx)<=0 then e.u=0 end
    e.u=clip(e.u,limit*(1+config.skid_fade))
  end
  local k=clip(e.u/e.sx,2)
  -- Source convention by default. Optional right-side reflection changes
  -- signed conicity and combined-slip offsets, never the fit coefficients.
  local side=paired and e.right and -1 or 1
  local fx,fy,_,_,mz=r20.force(e.load,e.alpha*side,k,e.gamma*side,e.vx)
  fy,mz=fy*side,mz*side
  -- Outside the fitted slip box, fade to a sliding force opposing patch motion.
  -- The R20 magnitude is retained. This avoids extrapolating the lateral shift at huge spin.
  local excess=max(abs(e.alpha)/road.ALPMAX,k/road.KPUMAX,k/road.KPUMIN)-1
  if excess>0 then
    local w=min(1,excess/config.skid_fade)
    w=w*w*(3-2*w)
    local lat=math.tan(e.alpha)
    local mag=sqrt((fx*fx+fy*fy)/max(1e-12,k*k+lat*lat))
    fx=fx+w*(k*mag-fx)
    fy=fy+w*(lat*mag-fy)
    mz=mz*(1-w)
  end
  fx,fy,mz=fx*e.grip,fy*e.grip,mz*e.grip
  e.fx=e.fx+fx; e.fy=e.fy+fy; e.mz=e.mz+mz; e.k=e.k+k
  return fx
end
local function brake(x,amount)
  return x-clip(x,amount)
end
local function front(e,h,b)
  local fx=patch(e)
  e.w=brake(e.w-h*fx*(b>0 and e.r or e.rl)/Jf,h*(b+e.rr)/Jf)
end
local function lock(dw,t,h)
  local ramp=t*d.diff_driveSideTorqueSign>=0 and d.diff_lockFractionAccel or d.diff_lockFractionDecel
  local cap=min(d.diff_T_capacity_max,d.diff_T_preload+.5*ramp*abs(t))
  local z=dw/d.diff_w_transition
  local mu=d.diff_kineticFrictionRatio+(1-d.diff_kineticFrictionRatio)*exp(-z*z)
  local f=cap*mu*tanh(-z)-d.diff_c_viscous*dw
  return clip(f,min(cap,.5*Jr*abs(dw)/h))
end
local function rear(l,r,h,t,b)
  local fl=patch(l); local fr=patch(r)
  -- The native rear axle tracks the target spin increments below. Charge
  -- rolling loss here once, before the coupled inertia and differential.
  local tl=-fl*l.r-l.rr*sign(l.w)
  local tr=-fr*r.r-r.rr*sign(r.w)
  local mean=(t+tl+tr)/total
  local dw=l.w-r.w
  local ls=lock(dw,t-mean*Jdrive,h)
  local diff=(.5*(tl-tr)+ls)/Jr
  local wl=l.w+h*(mean+diff)
  local wr=r.w+h*(mean-diff)
  if b>0 then
    -- Project two independent bounded brake torques through the coupled inertia.
    local plus,minus=1/total+.5/Jr,1/total-.5/Jr
    local q=.25*total*(wl+wr)
    local s=.5*Jr*(wl-wr)
    local bl,br=q+s,q-s
    local bound=b*h
    if abs(bl)<=bound and abs(br)<=bound then
      wl=0;wr=0
    else
      if abs(bl)>abs(br) then
        bl=clip(bl,bound);br=clip((wr-minus*bl)/plus,bound)
      else
        br=clip(br,bound);bl=clip((wl-minus*br)/plus,bound)
      end
      wl=wl-plus*bl-minus*br
      wr=wr-plus*br-minus*bl
    end
  end
  l.w=wl;r.w=wr
end
local loss=config.defaults.loss_rpm_W
local function freeLoss(rpm)
  local j=min(#loss-1,1+math.floor(rpm/1000))
  local a,b=loss[j],loss[j+1]
  return a[2]+(b[2]-a[2])*(rpm-a[1])/(b[1]-a[1])
end
local map=ac.getScriptSetupValue('B27_PEDAL_MODE')
local mode=ac.getScriptSetupValue('B27_MATCH')
local pair=ac.getScriptSetupValue('B27_PAIRING')
local matching=true
local actuator=0
local pedalMode=0
local accelerator=0
local function motor(dt)
  ac.setEngineStalling(false)
  ac.overrideEngineTorque(0)
  ac.setClutchMaxTorque(0)
  ph.clutch=0
  ac.setDifferentialCoast(0); ac.setDifferentialPower(0); ac.setDifferentialPreload(0)
  local rpm=abs(.5*(wheels[2].w+wheels[3].w))*g*30/pi
  ac.setEngineRPM(max(1,rpm))
  ac.setExtraTorque(max(1,rpm)*config.drag_comp)
  local pedal=max(0,min(ph.gas,1))
  if pedalMode==0 then
    -- More travel for small exit requests. Full pedal still requests full torque.
    local a=config.progressive_linear_share
    pedal=pedal*(a+(1-a)*pedal)
  elseif pedalMode==1 then
    pedal=min(.65*pedal,accelerator+1.55*dt)
  end
  accelerator=pedal
  local gear=ph.gear==2 and 1 or ph.gear==0 and -1 or 0
  if rpm>=config.motor.rpm_max_peak or ph.areControlsLocked then pedal=0 end
  local m=config.motor
  local om=rpm*pi/30
  local req=min(config.vcu.tau_max*pedal*max(config.vcu.w_eps,om),config.power)
  local mech=max(0,min(m.P_mech_peak,req*m.eta_mot-freeLoss(rpm)))
  local t=min(m.T_peak,m.Kt_Nm_per_A*m.I_peak_2min,mech/sqrt(om*om+m.w_eps*m.w_eps))
  -- Limit propulsion by actual road speed, independently of wheel slip.
  -- The 6500 rpm shaft guard remains. No velocity clamp, braking or regen.
  local room=config.speed_limit_mps-ph.speedKmh/3.6
  local requested=min(t,max(0,room*config.speed_taper_Nm_per_mps))*gear
  local tau=config.defaults.torque_time_s
  local delta=(requested-actuator)*(1-exp(-dt/tau))
  local delivered=requested-delta*tau/dt
  actuator=actuator+delta
  if gear==0 or ph.areControlsLocked then actuator=0;delivered=0;accelerator=0 end
  ph.controllerInputs[16]=rpm
  ph.controllerInputs[17]=delivered
  return delivered*g
end
-- AC's box supplies the three diagonal moments. Complete the sprung
-- inertia tensor with the products from the same BobSim mass model.
-- M_delta = -(delta_I * domega/dt + omega x delta_I * omega).
-- Keep the full hub yaw inertia and AC's own tire normal loads in both modes.
-- Angular acceleration is the last 3 ms difference. Cap the result on impact.
local xy,xz,yz=config.products[1],config.products[2],config.products[3]
local px,py,pz=nil,nil,nil
local correction=vec3()
local function tensor(dt)
  local w=ph.localAngularVelocity
  local x,y,z=w.z,w.x,w.y    -- body forward, left, up
  local ax,ay,az=(x-(px or x))/dt,(y-(py or y))/dt,(z-(pz or z))/dt
  px,py,pz=x,y,z
  if not matching or ph.areControlsLocked or ph.speedKmh<1 then return end
  local hx,hy,hz=xy*y+xz*z,xy*x+yz*z,xz*x+yz*y
  local tx=-(xy*ay+xz*az+y*hz-z*hy)
  local ty=-(xy*ax+yz*az+z*hx-x*hz)
  local tz=-(xz*ax+yz*ay+x*hy-y*hx)
  local scale=min(1,120/max(1e-6,sqrt(tx*tx+ty*ty+tz*tz)))
  correction.x=ty*scale; correction.y=tz*scale; correction.z=tx*scale
  ph.controllerInputs[31]=scale*sqrt(tx*tx+ty*ty+tz*tz)
  ac.addTorque(correction,true)
end
local lastHand=nil
local dHand=0
local function steer(dt)
  local a=ph.steer
  ph.controllerInputs[19]=a
  if not matching or ph.areControlsLocked or not lastHand then
    lastHand=a;dHand=0
    return
  end
  -- A bounded lead cancels the native rack delay. No change to the static ratio.
  local rate=clip((a-lastHand)/dt,4.5)
  lastHand=a
  dHand=dHand+(rate-dHand)*(1-exp(-dt/config.lead_tau))
  ph.steer=clip(a+clip(dHand*config.lead_s,.025),1)
end
local function unload()
  for i=0,3 do wheels[i].u=0;wheels[i].v=0 end
  actuator=0;accelerator=0;lastHand=nil;dHand=0
  px,py,pz=nil,nil,nil
end
ac.onCarJumped(0,unload)
function script.update(dt)
  if not ph then ph=ac.accessCarPhysics() end
  if not ph or dt<=0 then return end
  if not mode then mode=ac.getScriptSetupValue('B27_MATCH') end
  matching=not mode or mode()>=.5
  ph.controllerInputs[20]=matching and 1 or 0
  if not pair then pair=ac.getScriptSetupValue('B27_PAIRING') end
  paired=not pair or pair()>=.5
  ph.controllerInputs[21]=paired and 1 or 0
  -- Preserve two retired telemetry slots as zero for older readers.
  ph.controllerInputs[29]=0;ph.controllerInputs[30]=0;ph.controllerInputs[31]=0
  steer(dt)
  tensor(dt)
  local n=config.substeps
  local h=dt/n
  if not map then map=ac.getScriptSetupValue('B27_PEDAL_MODE') end
  pedalMode=map and math.floor(map()+.5) or 0
  ph.controllerInputs[18]=pedalMode
  local maxBrake=pedalMode==1 and config.practice_brake_max or config.brake_max
  local b=max(0,min(1,ph.brake))*maxBrake
  local bf=b*config.beta
  local br=b-bf
  for i=0,3 do prepare(i,dt,h) end
  ph.controllerInputs[27]=wheels[0].rrN+wheels[1].rrN+wheels[2].rrN+wheels[3].rrN
  ph.controllerInputs[28]=ph.wheels[0].mz+ph.wheels[1].mz
  local t=motor(dt)
  -- AC can keep the car asleep with the native clutch disconnected. Wake
  -- it only for a driver-requested launch in D or R. Keep brake authority.
  if abs(t)>.1 and ph.speedKmh<5 and ph.gas>.001 and not ph.areControlsLocked then
    ac.awakeCarPhysics()
  end
  for j=1,n do
    front(wheels[0],h,bf);front(wheels[1],h,bf)
    rear(wheels[2],wheels[3],h,t,br)
  end
  for i=0,3 do
    local e,w=wheels[i],ph.wheels[i]
    w.finalForceMult.x=0;w.finalForceMult.y=0
    w.finalForceOffset.x=-e.fx/n;w.finalForceOffset.y=e.fy/n*e.blend
    local trim=bf>0 and e.fx/n*(e.r-e.rl)*sign(w.angularSpeed) or 0
    -- The free front wheels need the same resisting moment in AC and the
    -- substep predictor. Neither pedal position nor motor torque is edited.
    ac.overrideBrakesTorque(i,i<2 and max(0,bf+trim+e.rr) or 0,0)
    local mz=e.mz/n*e.blend
    -- Native aligning torque remains active after the planar force override.
    -- Subtract its previous sample and apply R20 once at this hub.
    local nrm=w.contactNormal
    local moment=mz-w.mz
    if i<2 then
      frontMoment(i,w,nrm,moment)
    else
      torqueVector.x=nrm.x*moment;torqueVector.y=nrm.y*moment;torqueVector.z=nrm.z*moment
      ac.addTorque(torqueVector,false,i)
    end
    ph.controllerInputs[3*i]=e.alpha
    ph.controllerInputs[3*i+1]=e.k/n
    ph.controllerInputs[3*i+2]=mz
    ph.controllerInputs[12+i]=e.w
  end
  -- Map the target spin increments into the native rear axle's common and differential modes.
  local l,r=wheels[2],wheels[3]
  local dl=(l.w-ph.wheels[2].angularSpeed)/dt
  local dr=(r.w-ph.wheels[3].angularSpeed)/dt
  local info=ac.getCarPhysics(0)
  local coupled=info and info.clutchState>=.999999
  -- The axle impulse check found 0.04 kg m^2 in AC's common mode in
  -- addition to the explicit input rotor. It is cancelled in this mapping.
  local shaft=config.gear_J+(coupled and config.motor_J or 0)
  local Jnative=(ph.gear==1 and 0 or shaft*g*g)+2*Jr+.04
  local avg=.25*Jnative*(dl+dr)
  local dif=.5*Jr*(dl-dr)
  ac.addElectricTorque(2,avg+dif+l.fx/n*l.rl,true)
  ac.addElectricTorque(3,avg-dif+r.fx/n*r.rl,true)
end
