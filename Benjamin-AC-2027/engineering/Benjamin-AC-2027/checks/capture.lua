-- Private test rig only. Appended to a temporary lab instance.
-- No injected control or logging code is shipped to the driver.
local driverOriginal = script.update
local W = ac.accessCarPhysics()
local simState = ac.getSim()
local ok,sh=pcall(ac.connect,{ac.StructItem.key('B27_validationV1'),x=ac.StructItem.array(ac.StructItem.float(), 65536)},true,ac.SharedNamespace.Shared)
ac.log('B27 lab ready '..tostring(ok)..' '..tostring(W~=nil))
if not ok then ac.log('B27 map unavailable '..tostring(sh)) end
local count,elapsed=0,0
local cmdDrive=0
local vi=0
local function run(dt)
  if not sh or not ok then return end
  local p=sh.x
  p[0]=2741
  p[2]=dt
  p[3]=W.areControlsLocked and 1 or 0
  p[4]=simState.isInMainMenu and 1 or 0
  p[5]=W.speedKmh
  p[6]=W.rpm
  p[7]=W.gear
  p[8]=W.wheels[0].load
  if p[10]~=0 and not W.areControlsLocked then
    if p[19]~=cmdDrive then cmdDrive=p[19] elapsed=0 vi=0 end
    local th,bt,st,cl,gear=p[11],p[12],p[13],p[14],p[15]
    local duration=p[16]
    if p[10]==2 or p[10]==4 then
      local j=math.min(math.floor(elapsed/.003+.501),math.max(0,p[18]-1))
      local ix=41472+j*5
      th,bt,st,cl,gear=p[ix],p[ix+1],p[ix+2],p[ix+3],p[ix+4]
    end
    if p[10]==3 or (p[10]==4 and elapsed+.001<p[30] and p[26]>0) then
      local err=p[26]-W.speedKmh/3.6
      local u=math.min(1,math.max(-1,err*.39+vi))
      if math.abs(err)<.38 then vi=math.min(.3,math.max(-.2,vi+1.1*dt*err)) end
      th=math.min(.60,1.5*elapsed,math.max(0,u))
      bt=math.min(.35,math.max(0,-.8*u))
      local st0=0
      for j=1,3 do
        local a=p[26+j]
        local frac=math.min(1,math.max(0,(elapsed-p[30]-(j-1)*p[31])/math.max(.001,p[32])))
        st0=st0+(a-st0)*frac*frac*(3-2*frac)
      end
      st=-st0/120
    end
    if p[10]==5 then
      -- Stationary chassis compliance checks only (separate, windowed pulses).
      local function pulse(t,d)
        local x=(elapsed-t)/d
        return (x>0 and x<1) and math.sin(math.pi*x)^2 or 0
      end
      local v=-350*pulse(.21,.24)
      local r=170*pulse(1.68,.21)
      local m=240*pulse(3.21,.3)
      ac.awakeCarPhysics()
      W.controllerInputs[26]=v;W.controllerInputs[27]=r;W.controllerInputs[28]=m
      ac.addForce(origin,true,vec3(0,v,0),false)
      ac.addTorque(vec3(m,0,r),true)
    end
    if elapsed>=duration and duration>0 then th,bt,st=0,.14,0 end
    if p[34]>0 and elapsed<.13 then
      local val=p[34]-1
      local s1=ac.setScriptSetupValue("B27_MATCH",p[35]>0 and 0 or 1)
      local s2=ac.setScriptSetupValue("B27_PEDAL_MODE",val)
      ac.setScriptSetupValue('B27_PAIRING',p[36]>.5 and 1 or 0)
      if elapsed<.005 then
        for i,id in ipairs({"B27_MATCH","B27_PEDAL_MODE"}) do
          local m1=ac.getScriptSetupValue(id)
          local m2=ac.getSetupValue(id)
          ac.log("B27 setup "..id.." result "..tostring(s1).." "..tostring(s2).." map "..tostring(m1 and m1()).." val "..tostring(m2 and m2()))
        end
      end
    end
    W.gas=th; W.brake=bt; W.steer=st; W.clutch=cl; W.handbrake=0
    W.requestedGearIndex=gear
    if W.gear==1 and gear==2 then W.gearUp=true else W.gearUp=false end
    if W.gear==2 and gear==1 then W.gearDown=true else W.gearDown=false end
    elapsed=elapsed+dt
  end
  p[9]=elapsed
end
local function logFrame(dt)
  if not ok then return end
  local p=sh.x
  local ix=256+(count%256)*160
  p[ix]=count
  p[ix+1]=elapsed
  p[ix+2]=dt
  p[ix+3]=W.gear
  p[ix+4]=W.gas
  p[ix+5]=W.brake
  p[ix+6]=W.controllerInputs[19]
  p[ix+7]=W.clutch
  p[ix+8]=W.speedKmh
  p[ix+9]=W.rpm
  p[ix+10]=W.engineTorque
  p[ix+11]=W.ffb
  p[ix+12]=W.areControlsLocked and 1 or 0
  p[ix+13]=W.drivetrainRootVelocity
  p[ix+14]=W.drivetrainDriveVelocity
  p[ix+15]=cmdDrive
  local function vec(j,v)
    p[ix+j]=v.x; p[ix+j+1]=v.y; p[ix+j+2]=v.z
  end
  vec(16,W.position);vec(19,W.localVelocity);vec(22,W.localAngularVelocity)
  p[ix+25]=W.controllerInputs[16];p[ix+26]=W.controllerInputs[17];p[ix+27]=W.gForces.z;vec(28,W.up);vec(31,W.look);vec(34,W.side)
  p[ix+37]=W.steer
  p[ix+38]=W.controllerInputs[20]
  p[ix+39]=simState.isInMainMenu and 1 or 0
  for i=0,3 do
    local w=W.wheels[i]; local n=40+30*i
    p[ix+n]=w.angularSpeed; p[ix+n+1]=w.slipAngle; p[ix+n+2]=w.slipRatio
    p[ix+n+3]=w.load; p[ix+n+4]=w.fx;p[ix+n+5]=w.fy; p[ix+n+6]=w.mz
    p[ix+n+7]=w.suspensionTravel;p[ix+n+8]=w.damperSpeed;p[ix+n+9]=W.controllerInputs[12+i];p[ix+n+10]=w.dy
    p[ix+n+11]=w.ndSlip
    vec(n+12,w.position);vec(n+15,w.look);vec(n+18,w.side);vec(n+21,w.velocity);vec(n+24,w.contactPoint)
    p[ix+n+27]=W.controllerInputs[3*i];p[ix+n+28]=W.controllerInputs[3*i+1];p[ix+n+29]=W.controllerInputs[3*i+2]
  end
  if p[20]==0 then
    local b=ac.getCarPhysics(0)
    if b then
      p[ix+27]=b.clutchState;p[ix+39]=W.controllerInputs[18];p[ix+14]=W.controllerInputs[21]
      p[ix+10]=W.controllerInputs[29];p[ix+12]=W.controllerInputs[30];p[ix+13]=W.controllerInputs[31]
      for j=0,3 do
        local n=40+30*j
        p[ix+n+2]=W.controllerInputs[22+j]
        p[ix+n+10]=W.wheels[j].finalForceOffset.x; p[ix+n+11]=W.wheels[j].finalForceOffset.y
      end
    end
  end
  if p[10]==5 then
    p[ix+13]=W.controllerInputs[26];p[ix+14]=W.controllerInputs[27];p[ix+27]=W.controllerInputs[28]
  end
  count=count+1
  p[1]=count
end
function script.update(dt)
  run(dt)
  driverOriginal(dt)
  logFrame(dt)
end
