"""Check both shipped physics scripts in LuaJIT with a minimal CSP stand-in.

Usage: python tests/test_car.py dist/Benjamin-AC-2027-v1.1.0.zip
Requires lupa. No game session or wheel is opened. Live AC evidence is separate.
"""
from pathlib import Path
import configparser
import sys
import zipfile

from lupa import luajit21

STUB = """
local function vec3(x,y,z) return {x=x or 0,y=y or 0,z=z or 0} end
local function noop() end
local W = {steer=0,gas=0,brake=0,gear=2,areControlsLocked=false,speedKmh=0,
           wheels={},controllerInputs={},up=vec3(0,1,0),localAngularVelocity=vec3()}
local function close(a,b) assert(math.abs(a-b)<1e-7, a..' vs '..b) end
local pMode,mirror=0,1
local brakes,shaft={},{}
local awake=0
local moments={}
local function zeroMoment()
  for j=0,1 do moments[j]={x=0,y=0,z=0,mx=0,my=0,mz=0,n=0} end
end
local script={}
local ac={
  accessCarPhysics=function() return W end,
  getScriptSetupValue=function(id)
    if id=='B27_PAIRING' then return function() return mirror end end
    if id=='B27_PEDAL_MODE' then return function() return pMode end end
    error('Unexpected setting '..id)
  end,
  getCarWheelSurface=function() return {grip=1} end,
  getCarPhysics=function() return {clutchState=0} end,
  awakeCarPhysics=function() awake=awake+1 end,
  setDifferentialCoast=noop,setDifferentialPower=noop,setDifferentialPreload=noop,
  setClutchMaxTorque=noop,setEngineStalling=noop,overrideEngineTorque=noop,
  setEngineRPM=noop,setExtraTorque=noop,addForce=noop,onCarJumped=noop,
  addTorque=function(t,localTorque,j) assert(not j or j>1,'double front moment') end,
  overrideBrakesTorque=function(j,t,h) assert(t>=0 and h==0);brakes[j]=t end,
  addElectricTorque=function(j,t) shaft[j]=t end,
  addHubForce2=function(j,p,f,drive,steer)
    assert(j<2 and not drive and steer==1)
    local a=moments[j]
    a.x=a.x+f.x; a.y=a.y+f.y; a.z=a.z+f.z; a.n=a.n+1
    a.mx=a.mx+p.y*f.z-p.z*f.y
    a.my=a.my+p.z*f.x-p.x*f.z
    a.mz=a.mz+p.x*f.y-p.y*f.x
  end
}
"""

CHECKS = """
local expected=...
assert(matching==expected)
local function wheel(j,f,v)
  W.wheels[j]={side=vec3(1,0,0),contactNormal=vec3(0,1,0),load=f,fx=0,fy=0,mz=0,
               velocity=vec3(0,0,v),angularSpeed=v/R,position=vec3(21+j,1,-23+j),
               finalForceMult=vec3(),finalForceOffset=vec3()}
end
local function tick(speed,gas,braking,gear,load,locked)
  zeroMoment()
  W.speedKmh=math.abs(speed)*3.6; W.gas=gas; W.brake=braking; W.gear=gear
  W.areControlsLocked=locked or false
  awake=0
  for j=0,3 do wheel(j,load or 650,speed) end
  script.update(.003)
  local u=W.controllerInputs
  assert(u[26]==27 and u[20]==(expected and 1 or 0))
  assert(u[21]==mirror and u[18]==pMode)
  assert(W.gas==gas and W.brake==braking)
  return u
end
local u=tick(0,0,0,2)
assert(awake==0)
close(u[27],0);close(brakes[0],0)
tick(0,0,1,2);close(brakes[0],337.5*.84)
for _,sign in ipairs({1,-1}) do
  unload()
  local v=sign*15
  u=tick(v,0,0,sign==1 and 2 or 0)
  close(u[27],.0245*650*4)
  close(brakes[0],.0245*650*(R-650/road.VERTICAL_STIFFNESS))
  close(brakes[2],0)
  for j=0,3 do assert(math.abs(u[12+j])<math.abs(v/R),'spin must dissipate') end
  close(u[2],-u[5]);close(u[8],-u[11])
  close(W.wheels[0].finalForceOffset.y,-W.wheels[1].finalForceOffset.y)
  assert(awake==0)
end
unload()
u=tick(12,0,0,2,0)
close(u[27],0);close(brakes[0],0)
for j=0,3 do close(u[12+j],12/R) end
-- Force couple on sloping ground and at a position far from the origin.
for _,tq in ipairs({-64.5,0,42.1}) do
  zeroMoment()
  local n=vec3(0,.8,.6)
  frontMoment(0,W.wheels[0],n,tq)
  local a=moments[0]
  assert(a.n==2)
  close(a.x,0);close(a.y,0);close(a.z,0)
  close(a.mx,0);close(a.my,.8*tq);close(a.mz,.6*tq)
end
unload()
tick(0,.25,0,2);assert(awake==1)
tick(0,.25,0,1);assert(awake==0)
tick(0,.25,0,0);assert(awake==1)
tick(0,.25,0,2,650,true);assert(awake==0)
for mode=0,2 do
  pMode=mode
  unload()
  close(tick(33.528,1,0,2)[17],0)
  close(tick(36,1,0,2)[17],0)
  assert(tick(12,1,0,2)[17]>0)
end
pMode=0;mirror=0
unload()
u=tick(12,.32,0,2)
close(u[2],u[5])
local roadTorque=u[17]
unload()
pMode=2
local linearTorque=tick(12,.32,0,2)[17]
assert(roadTorque>0 and roadTorque<linearTorque)
unload()
local full=tick(12,1,0,2)[17]
unload()
pMode=0
close(full,tick(12,1,0,2)[17])
"""

def main(path):
    with zipfile.ZipFile(path) as package:
        scripts = [f for f in package.namelist() if f.endswith("/data/script.lua")]
        if len(scripts) != 2:
            raise ValueError("Expected the two 2027 cars")
        for filename in scripts:
            config = configparser.ConfigParser(interpolation=None)
            config.read_string(package.read(filename.replace("script.lua", "setup.ini")).decode())
            defaults = {config[s]["ID"]: config[s].getint("DEFAULT")
                        for s in config.sections() if s.startswith("CUSTOM_SCRIPT_ITEM_")}
            if defaults != {"B27_PEDAL_MODE": 0, "B27_PAIRING": 1}:
                raise ValueError(f"Unexpected setup defaults {defaults}")
            enabled = "_off/" not in filename
            engine = luajit21.LuaRuntime(unpack_returned_tuples=True)
            engine.execute(STUB + package.read(filename).decode() + CHECKS, enabled)
            print("PASS", "ON" if enabled else "OFF",
                  "mirroring, brakes, losses, force couple, wake, limiter and throttle")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
