-- Samples from the Orion onboards at COTA and UTA. The controls below read
-- Benjamin. They never change the powertrain, tire forces or controller settings.
if ac.getCarID(0)~='lhre_benjamin27_r20' then return end
local index=0
local state=ac.getCar(index)
local path = ac.getFolder(ac.FolderID.ContentCars)..'/lhre_benjamin27_r20/extension/'
-- No native engine bank is shipped. On CSP 0.2.11 the app sees silent
-- engine/transmission buses for this car. Route through Car Components.
-- Respect the saved engine and transmission gains as well as the live bus.
local settings=ac.INIConfig.load(ac.getFolder(ac.FolderID.Cfg)..'/audio.ini')
local function savedGain(name,default)
  return math.min(1,math.max(0,settings:get('LEVELS',name,default)))
end
local engine=savedGain('ENGINE',1)
local gearbox=savedGain('TRANSMISSION',engine)
local channels = {}
local names = {'low','pull','top','lift','overrun','body','fan'}
local printed = false
local function start()
  for i,name in ipairs(names) do
    local e = ac.AudioEvent.fromFile({filename=path..'orion_'..name..'.wav',use3D=true,loop=true,
      minDistance=2.4,maxDistance=140,useOcclusion=false,dopplerEffect=1}, true)
    e.volume=0
    e.cameraInteriorMultiplier=1
    e:setVolumeChannel(ac.AudioChannel.CarComponents)
    e:setPosition(state.position,state.look,state.up,state.velocity)
    e:start()
    channels[i]=e
    ac.log('Benjamin27 Orion sample '..name..' valid='..tostring(e:isValid()))
  end
end

local function smooth(lo,hi,v)
  local t=math.max(0,math.min(1,(v-lo)/(hi-lo)))
  return t*t*(3-2*t)
end

local speed,effort,body,master=0,0,0,0
local overlap=0
local rpmPerKmh=3.31*30/(math.pi*.2008215304297*3.6)
local function mix(i,gain,ratio,active)
  local e=channels[i]
  e.pitch=math.min(1.99,math.max(.14,ratio))
  e.volume=master*math.max(0,gain)*((i==4 or i==5) and gearbox or engine)
  if active and not e:isPlaying() then e:start() end
end

local function audio(dt)
  if not state then state=ac.getCar(index) end
  if not state then return end
  local ph=ac.getCarPhysics(index)
  -- Wait for the car physics callback before creating native audio events.
  if #channels==0 then
    if not ph then return end
    start()
  end
  -- CSP apps use world coordinates. Supply both position and velocity.
  local motor=state.position-state.look*.58-state.up*.10
  local chassis=state.position-state.look*.18-state.up*.10
  local fan=state.position-state.look*.58+state.up*.19
  for i,e in ipairs(channels) do
    e:setPosition(i==7 and fan or i==6 and chassis or motor,state.look,state.up,state.velocity)
  end
  local sim=ac.getSim()
  local active=not sim.isPaused and not sim.isInMainMenu
  local k=math.min(.1,math.max(.00001,dt))
  local rpm=math.min(7100,math.max(0,state.rpm))
  local demand=math.max(0,state.gas)
  if ph then
    local tq=math.max(0,ph.scriptControllerInputs[17])
    local load=math.min(1,math.max(tq/219.6,tq*rpm*math.pi/30/76000))
    demand=.12*demand+.88*load
  end
  -- Unloaded spinning wheels can reverse during recovery. Crossfade to
  -- rolling RPM on lift, without feeding this audio signal back to physics.
  local rolling=math.abs(state.speedKmh)*rpmPerKmh
  local coastBlend=1-smooth(.005,.05,demand)
  local target=rpm+coastBlend*(math.min(7100,rolling)-rpm)
  local accel=1-math.exp(-k*(36-25*coastBlend))
  speed=speed+(target-speed)*accel
  if active and math.abs(state.speedKmh)<3 and state.gas>.05 and state.brake>.05 then
    if overlap<.3 and overlap+k>=.3 then
      ac.log(string.format('2027 pedal overlap gas=%.2f brake=%.2f gear=%d rpm=%.0f',state.gas,state.brake,state.gear,rpm))
    end
    overlap=overlap+k
  else
    overlap=0
  end
  effort=effort+(demand-effort)*(1-math.exp(-k*(demand>effort and 18 or 12)))
  local velocity=math.min(1,math.abs(state.speedKmh)/144)
  body=body+(velocity-body)*(1-math.exp(-k*9))
  local level=active and (state.isCameraOnBoard and .90 or .97) or 0
  master=active and master+(level-master)*(1-math.exp(-k*22)) or 0
  local moving=smooth(45,530,speed)
  local roll=smooth(0,13,math.abs(state.speedKmh))
  local high=math.min(1,speed/6500)
  local lowToMid=smooth(1040,1720,speed)*(math.pi*.5)
  local midToHigh=smooth(2100,3210,speed)*(math.pi*.5)
  local low,mid,top=math.cos(lowToMid),math.sin(lowToMid)*math.cos(midToHigh),math.sin(midToHigh)
  local drive=smooth(.015,.65,effort)*(math.pi*.5)
  local power=moving*(.31+.39*effort)*math.sin(drive)
  local coast=moving*(.26+.085*high+.05*state.brake)*math.cos(drive)
  mix(1,moving*low*(.26+.35*effort),speed/960,active)
  mix(2,power*mid,speed/1800,active)
  mix(3,power*top*(1-.22*high),speed/3600,active)
  mix(4,coast*mid,speed/1950,active)
  mix(5,coast*top*(1-.24*high),speed/3600,active)
  -- Chassis noise has a much flatter spectrum than the moving orders. Use
  -- ground speed to avoid a rush of air when the rear wheels spin at low speed.
  mix(6,roll*(.105+.21*body+.205*effort),.89+.23*body,active)
  mix(7,.064+.023*high,.99+.026*high,active)
  if not printed and speed>1200 then
    printed=true
    local count=0
    for i=1,#channels do if channels[i]:isPlaying() then count=count+1 end end
    ac.log('Benjamin27 Orion running '..count..' rpm '..math.floor(speed)..' load '..effort)
  end
end

function script.update(dt)
  audio(dt)
end
