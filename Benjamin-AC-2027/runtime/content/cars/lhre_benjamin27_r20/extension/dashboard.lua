-- Benjamin DIL. Orion samples mapped to the Benjamin shaft speed and torque.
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
    shoulder=vec3(.178*side,.551,-.021895264),pole=vec3(side*.37,-1,-.20),side=side}
end
local wheel=ac.findNodes('STEER_LR')
local function driver()
  originalRig:setVisible(false)
  originalMeshes:setVisible(false)
  local active=not state.isCameraOnBoard
  pilot:setVisible(active)
  if not active or wheel:size()==0 then return end
  local tr=wheel:getTransformationRaw()
  if not tr then return end
  for _,arm in ipairs(armParts) do
    -- AC wraps the steering node at its bind pose, then turns its local axes.
    local h=tr.side*(arm.side*.104)-tr.look*.010
    local wrist=vec3(h.x,.509+.88417*h.y-.46715*h.z,.517104736+.46715*h.y+.88417*h.z)
    local axis=wrist-arm.shoulder
    local d=math.max(.016,axis:length())
    axis:scale(1/d)
    local reach=(d*d+.305^2-.306^2)/(2*d)
    local bend=math.sqrt(math.max(.0001,.305^2-reach*reach))
    local normal=(arm.pole-axis*arm.pole:dot(axis)):normalize()
    local elbow=arm.shoulder+axis*reach+normal*bend
    arm.upper:setPosition(arm.shoulder):setOrientation((elbow-arm.shoulder):normalize(),vec3(0,1,0))
    arm.lower:setPosition(elbow):setOrientation((wrist-elbow):normalize(),vec3(0,1,0))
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
  if not state then state=ac.getCar(index) end
  if not state then return end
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
  if math.abs(state.speedKmh)<3 and state.brake>.05 and state.gas>.05 then
    label(string.format('BRAKE %d%%',math.floor(100*state.brake+.5)),22,16,151,orange)
  end
  ui.drawRectFilled(vec2(16,234),vec2(16+229*state.brake,247),orange)
  ui.drawRectFilled(vec2(496-229*state.gas,234),vec2(496,247),teal)
end
