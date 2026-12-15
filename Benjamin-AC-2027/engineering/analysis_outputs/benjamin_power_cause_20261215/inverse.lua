-- Instrumented copy only. Flat pad. Added after the driver and private recorder.
-- Keep all changes gated to our command window. AC controls and force law are unchanged.
local diagForce = vec3()
local diagPitch = vec3()
local function diagTest(dt)
  diagMode,diagTick,diagNormal,diagInput=0,-1,0,nil
  jh=config.yaw_hubs*config.yaw_fraction
  if not sh or sh.x[10]~=4 or W.areControlsLocked then return end
  local p=sh.x
  diagMode=math.floor(.5+p[22])
  diagTick=math.floor(.5+elapsed/.003)-1-math.floor(.5+p[30]/.003)
  if diagMode>=8 then
    if diagTick>=0 then diagInput=p end
    return
  end
  if diagMode>=4 then jh=config.yaw_hubs end
  if diagMode%4>=2 then
    -- Body-left axis. Offset between sprung and whole-vehicle CG times sprung weight.
    diagPitch.x=config.cg_shift*config.sprung*9.80665*W.up.y
    ac.addTorque(diagPitch,true)
  end
  if diagMode%2==1 and W.speedKmh>6 then
    -- Reproduce the reduced heave acceleration from body-lateral tire force only.
    -- On the flat pad, the horizontal projection of body left is the transverse axis.
    local l=W.side
    local h=sqrt(l.x*l.x+l.z*l.z)
    local sum=0
    for i=0,3 do
      local w=W.wheels[i]
      local a=w.side
      local inv=1/max(.9,h*sqrt(a.x*a.x+a.z*a.z))
      local fy=(a.x*l.x+a.z*l.z)*w.fy
      local fx=(-a.z*l.x+a.x*l.z)*(-w.fx)
      sum=sum+(fx+fy)*inv
    end
    diagNormal=config.sprung/config.mass*sum*l.y/max(.9,W.up.y)
    diagForce.y=diagNormal
    ac.addForce(origin,true,diagForce,false)
  end
end
