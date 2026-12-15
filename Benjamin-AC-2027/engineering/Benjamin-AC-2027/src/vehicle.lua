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
local wheels={}
for i=0,3 do wheels[i]={u=0,v=0,right=(i%2==1)} end
local paired=false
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
  e.w=brake(e.w-h*fx*(b>0 and e.r or e.rl)/Jf,h*b/Jf)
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
  local tl=-fl*l.r; local tr=-fr*r.r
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
local practice=0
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
  if practice==1 then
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
  local requested=t*gear
  local tau=config.defaults.torque_time_s
  local delta=(requested-actuator)*(1-exp(-dt/tau))
  local delivered=requested-delta*tau/dt
  actuator=actuator+delta
  if gear==0 or ph.areControlsLocked then actuator=0;delivered=0;accelerator=0 end
  ph.controllerInputs[16]=rpm
  ph.controllerInputs[17]=delivered
  return delivered*g
end
local origin=vec3(0,config.cg_z,config.cg_shift)
local align=vec3(0,0,0)
local function frameCorrection()
  -- In BobSim's reduced equations the contact forces are resolved in the body
  -- frame. AC resolves the same forces in a road frame. Match the tangential
  -- difference at the CG, without changing either the tyre or motor curves.
  local nx,ny,nz=0,0,0
  local contacts=0
  for i=0,3 do
    local w=ph.wheels[i]
    if w.load>5 then
      local n=w.contactNormal
      local load=min(w.load,1400)
      nx=nx+n.x*load;ny=ny+n.y*load;nz=nz+n.z*load
      contacts=contacts+1
    end
  end
  local len=sqrt(nx*nx+ny*ny+nz*nz)
  if len<100 or contacts<3 then return end
  nx=nx/len;ny=ny/len;nz=nz/len
  local u=ph.up
  local c=nx*u.x+ny*u.y+nz*u.z
  if c<.99 then return end
  local fade=min(1,ph.speedKmh/6)*min(1,len/(.85*config.mass*9.80665))
  local x,y,z=u.x-c*nx,u.y-c*ny,u.z-c*nz
  local scale=config.mass*9.80665*fade*min(1,.04/max(1e-8,sqrt(x*x+y*y+z*z)))
  align.x=scale*x;align.y=scale*y;align.z=scale*z
  ac.addForce(origin,true,align,false)
  -- Resolve the sprung share of the longitudinal reaction along the
  -- contact normal, at each hub. Omit the lateral normal term because
  -- it distorted the cornering response. No speed-squared forces.
  ph.controllerInputs[29]=scale*sqrt(x*x+y*y+z*z)
  local fraction=fade*config.sprung/config.mass
  for i=0,3 do
    local w=ph.wheels[i]
    if w.load>5 then
      local a=w.side
      local d=a.x*nx+a.y*ny+a.z*nz
      local inv=1/sqrt(max(.02,1-d*d))
      local f=((a.y*nz-a.z*ny)*u.x+(a.z*nx-a.x*nz)*u.y+(a.x*ny-a.y*nx)*u.z)*inv
      local reaction=fraction*clip(w.fx*f,45)
      ph.controllerInputs[30]=ph.controllerInputs[30]+reaction
      align.x=reaction*nx;align.y=reaction*ny;align.z=reaction*nz
      ac.addForce(w.position,false,align,false)
    end
  end
end
-- AC's box supplies the three diagonal moments. Complete the sprung
-- inertia tensor with the products from the same BobSim mass model.
-- M_delta = -(delta_I * domega/dt + omega x delta_I * omega).
-- BobSim's reduced yaw equation excludes the planar hub terms. In the
-- correlation setting, cancel only the tested fraction of this difference.
-- Angular acceleration is the last 3 ms difference. Cap the result on impact.
local xy,xz,yz=config.products[1],config.products[2],config.products[3]
local jh=config.yaw_hubs*config.yaw_fraction
local px,py,pz=nil,nil,nil
local correction=vec3()
local function tensor(dt)
  local w=ph.localAngularVelocity
  local x,y,z=w.z,w.x,w.y    -- body forward, left, up
  local ax,ay,az=(x-(px or x))/dt,(y-(py or y))/dt,(z-(pz or z))/dt
  px,py,pz=x,y,z
  if not matching or ph.areControlsLocked or ph.speedKmh<1 then return end
  local hx,hy,hz=xy*y+xz*z,xy*x+yz*z,xz*x+yz*y-jh*z
  local tx=-(xy*ay+xz*az+y*hz-z*hy)
  local ty=-(xy*ax+yz*az+z*hx-x*hz)
  local tz=-(xz*ax+yz*ay-jh*az+x*hy-y*hx)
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
  if dt<=0 then return end
  if not mode then mode=ac.getScriptSetupValue('B27_MATCH') end
  matching=not mode or mode()>=.5
  ph.controllerInputs[20]=matching and 1 or 0
  if not pair then pair=ac.getScriptSetupValue('B27_PAIRING') end
  paired=pair and pair()>=.5 or false
  ph.controllerInputs[21]=paired and 1 or 0
  ph.controllerInputs[29]=0;ph.controllerInputs[30]=0;ph.controllerInputs[31]=0
  steer(dt)
  tensor(dt)
  if matching then frameCorrection() end
  local n=config.substeps
  local h=dt/n
  if not map then map=ac.getScriptSetupValue('B27_PEDAL_MODE') end
  practice=map and map()>=.5 and 1 or 0
  ph.controllerInputs[18]=practice
  local b=max(0,min(1,ph.brake))*config.brake_max*(practice==1 and .34 or 1)
  local bf=b*config.beta
  local br=b-bf
  for i=0,3 do prepare(i,dt,h) end
  local t=motor(dt)
  for j=1,n do
    front(wheels[0],h,bf);front(wheels[1],h,bf)
    rear(wheels[2],wheels[3],h,t,br)
  end
  for i=0,3 do
    local e,w=wheels[i],ph.wheels[i]
    w.finalForceMult.x=0;w.finalForceMult.y=0
    w.finalForceOffset.x=-e.fx/n;w.finalForceOffset.y=e.fy/n*e.blend
    local trim=bf>0 and e.fx/n*(e.r-e.rl)*sign(w.angularSpeed) or 0
    ac.overrideBrakesTorque(i,i<2 and max(0,bf+trim) or 0,0)
    local mz=e.mz/n*e.blend
    -- Native aligning torque remains active after the planar force override.
    -- Subtract its previous sample and apply R20 once at this hub.
    local nrm=w.contactNormal
    local moment=mz-w.mz
    torqueVector.x=nrm.x*moment;torqueVector.y=nrm.y*moment;torqueVector.z=nrm.z*moment
    ac.addTorque(torqueVector,false,i)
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
