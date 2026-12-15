-- Original motor-order loops and instrumentation for the local R20 model.
local index = car and car.index or 0
local state = ac.getCar(index)
-- The visible pilot is our rigid, articulated model. Hide AC's unposed default.
local originalRig=ac.findNodes('DRIVER:?')
local originalMeshes=ac.findMeshes('DRIVER:?')
originalMeshes:setShadows(false):setVisible(false)
originalRig:setVisible(false)
local pilot=ac.findNodes('B27_PILOT')
local armParts={}
for _,s in ipairs({'L','R'}) do
  local side=s=='L' and 1 or -1
  armParts[#armParts+1]={
    upper=ac.findNodes('B27_BICEPS_'..s),lower=ac.findNodes('B27_WRIST_'..s),
    shoulder=vec3(.172*side,.585,-.217),pole=vec3(side*.32,-1,-.21),side=side}
end
local wheel=ac.findNodes('STEER_LR')
local function driver()
  originalRig:setVisible(false)
  originalMeshes:setVisible(false)
  local active=not state.isCameraOnBoard
  pilot:setVisible(active)
  if not active or wheel:size()==0 then return end
  local tr=wheel:getTransformationRaw()
  for _,arm in ipairs(armParts) do
    -- AC wraps the steering node at its bind pose, then turns its local axes.
    local h=tr.side*(arm.side*.131)-tr.look*.011
    local wrist=vec3(h.x,.534+.961262*h.y+.275637*h.z,.235-.275637*h.y+.961262*h.z)
    local axis=wrist-arm.shoulder
    local d=math.max(.016,axis:length())
    axis:scale(1/d)
    local reach=(d*d+.253^2-.255^2)/(2*d)
    local bend=math.sqrt(math.max(.0001,.253^2-reach*reach))
    local normal=(arm.pole-axis*arm.pole:dot(axis)):normalize()
    local elbow=arm.shoulder+axis*reach+normal*bend
    arm.upper:setPosition(arm.shoulder):setOrientation((elbow-arm.shoulder):normalize(),vec3(0,1,0))
    arm.lower:setPosition(elbow):setOrientation((wrist-elbow):normalize(),vec3(0,1,0))
  end
end
local path = ac.getFolder(ac.FolderID.ContentCars)..'/'..ac.getCarID(index)..'/extension/'
local channels = {}
local names = {'rotor','stator','reduction','fan'}
local printed = false
local function start()
  for i,name in ipairs(names) do
    local e = ac.AudioEvent.fromFile({filename=path..name..'.wav',use3D=true,loop=true,
      minDistance=2.4,maxDistance=140,useOcclusion=false,dopplerEffect=1}, true)
    e.volume=0
    e.cameraInteriorMultiplier=1
    e:setVolumeChannel(i==3 and ac.AudioChannel.Transmission or ac.AudioChannel.Engine)
    e:setPosition(vec3(0,-0.10,-0.58))
    e:start()
    channels[i]=e
    ac.log('Benjamin27 audio '..name..' valid='..tostring(e:isValid()))
  end
end
local u=0
local speed=0
local function audio(dt)
  if #channels==0 then start() end
  local sim=ac.getSim()
  local active=not sim.isPaused and not sim.isInMainMenu
  local a=1-math.exp(-math.min(.1,dt)*30)
  local rpm=math.min(7100,math.max(0,state.rpm))
  local ph=ac.getCarPhysics(index)
  local demand=math.max(0,state.gas)
  if ph then
    local tq=math.abs(ph.scriptControllerInputs[17])
    local load=math.min(1,math.max(tq/219.6,tq*rpm*math.pi/30/76000))
    demand=.16*demand+.84*load
  end
  u=u+(demand-u)*a
  speed=speed+(rpm-speed)*a
  local hi=math.min(1,speed/6200)
  local moving=math.min(1,speed/440)
  local pitch=math.max(.105,speed/3000)
  local amp=active and (state.isCameraOnBoard and .66 or .78) or 0
  local br=math.min(1,math.max(0,state.brake))
  local v1=moving*(.16+.14*hi+.14*u)
  local v2=moving*(.021+.46*u^1.35)*(.56+hi*.44)
  local v3=moving*(.1+.15*(1-u)+.065*br+.1*hi)
  local v4=.042+.061*hi
  for j=1,4 do
    local e=channels[j]
    e.pitch=j==4 and (.92+.19*hi) or pitch
    e.volume=amp*(j==1 and v1 or j==2 and v2 or j==3 and v3 or v4)
    if active and not e:isPlaying() then e:start() end
  end
  if not printed and speed>1200 then
    printed=true
    ac.log('Benjamin27 audio turning '..tostring(channels[1]:isPlaying())..' rpm '..math.floor(speed)..' pitch '..pitch)
  end
end
local white=rgbm(1,.97,.91,1)
local orange=rgbm(1,.32,.045,1)
local teal=rgbm(.15,.91,.86,1)
local dim=rgbm(.06,.11,.14,1)
local function label(s,size,x,y,c)
  ui.dwriteDrawText(s,size,vec2(x,y),c)
end
function script.update(dt)
  audio(dt)
  driver()
  ui.drawRectFilled(vec2(0,0),vec2(512,256),rgbm(.012,.022,.035,1))
  for j=0,19 do
    ui.drawRectFilled(vec2(8+25*j,8),vec2(29+25*j,27),state.rpm/6500>=(j+1)/20 and (j>15 and orange or teal) or dim)
  end
  label(string.format('%03d',math.min(999,math.floor(math.abs(state.speedKmh)+.5))),126,14,22,white)
  label('km/h',29,260,117,teal)
  label(state.gear==0 and 'N' or state.gear<0 and 'R' or 'D',112,385,34,orange)
  label(string.format('%04d RPM',math.floor(state.rpm<5 and 0 or state.rpm)),32,20,182,white)
  local telemetry=ac.getCarPhysics(index)
  local driverMode='B27 / R20'
  if telemetry then
    if telemetry.scriptControllerInputs[18]>.5 then driverMode='PRACTICE'
    elseif telemetry.scriptControllerInputs[20]<.5 then driverMode='RAW / R20' end
  end
  if telemetry then
    -- Four slip lamps arranged as seen from above. Illuminate only on an
    -- excursion past a fitted slip bound. These use R20 slip, not native AC slip.
    for j=0,3 do
      local slip=telemetry.scriptControllerInputs[3*j+1]
      local alpha=telemetry.scriptControllerInputs[3*j]
      local color=dim
      if slip<-.35 then color=rgbm(1,.08,.04,1)
      elseif slip>.25 then color=orange
      elseif math.abs(alpha)>.2138028333693 then color=rgbm(1,.76,.05,1) end
      local x,y=269+34*(j%2),56+27*math.floor(j/2)
      ui.drawRectFilled(vec2(x,y),vec2(x+19,y+21),color)
    end
    if telemetry.scriptControllerInputs[21]>.5 then label('PAIR',24,207,187,teal) end
    if telemetry.scriptControllerInputs[18]>.5 and telemetry.scriptControllerInputs[20]<.5 then
      driverMode='PRACT. RAW'
    end
  end
  label(driverMode,31,300,182,orange)
  ui.drawRectFilled(vec2(16,234),vec2(16+229*state.brake,247),orange)
  ui.drawRectFilled(vec2(496-229*state.gas,234),vec2(496,247),teal)
end
