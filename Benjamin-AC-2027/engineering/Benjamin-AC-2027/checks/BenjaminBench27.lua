-- This utility is installed only during an isolated single-car test.
local sim=ac.getSim()
local enabled=ac.getCarID(0)=='lhre_benjamin27_r20' and (ac.getTrackID()=='lhre_benjamin27_lab' or ac.getTrackID()=='magione')
local map=ac.writeMemoryMappedFile('B27_Session_41',{x=ac.StructItem.array(ac.StructItem.float(), 64)},true)
local p=map.x
ac.log('B27 session rig '..tostring(enabled))
local co=ac.connect({ac.StructItem.key('B27_validationV1'),x=ac.StructItem.array(ac.StructItem.float(), 65536)},true,ac.SharedNamespace.Shared)
local mm=ac.writeMemoryMappedFile('B27_Physics_41',{x=ac.StructItem.array(ac.StructItem.float(),1048576)},true)
local cursor=0
local function relay()
  local dst,src=mm.x,co.x
  local n=math.floor(src[1])
  if n<cursor then cursor=0 end
  if n>cursor+256 then cursor=n-256 end
  for i=cursor,n-1 do
    local to,from=256+(i%4608)*160,256+(i%256)*160
    for j=0,159 do dst[to+j]=src[from+j] end
  end
  cursor=n
  for i=0,9 do dst[i]=src[i] end
  if (dst[10]==2 or dst[10]==4) and dst[19]~=dst[40] then
    for i=0,math.min(4800,dst[18])*5-1 do src[41472+i]=dst[786432+i] end
    dst[40]=dst[19]
  end
  for i=11,36 do src[i]=dst[i] end
  src[10]=dst[10]
end
local camera=nil
local t,ctr=0,0
local function release()
  if camera then camera:dispose();camera=nil end
end
local function cameraStep()
  local car=ac.getCar(0)
  if p[10]==6 then
    p[10]=0
    local file=ac.getFolder(ac.FolderID.Root)..'/apps/lua/BenjaminBench27/frame_'..math.floor(p[12])..(p[12]>=500 and '.jpg' or '.png')
    ac.makeScreenshot(file,p[12]>=500 and ac.ScreenshotFormat.JPG or ac.ScreenshotFormat.PNG,function(err)
      p[13]=err and -1 or 1
      ac.log('B27 capture '..tostring(err))
    end)
  elseif p[10]==7 then
    p[10]=0
    if not camera then camera=ac.grabCamera('Benjamin acceptance') end
  elseif p[10]==8 then
    p[10]=0;release()
    ac.setCurrentCamera(ac.CameraMode.Drivable)
    ac.setCurrentDrivableCamera(p[11])
  end
  if camera then
    local c=car.position
    local right=vec3(-car.look.z,0,car.look.x):normalize()
    local a=c+right*p[14]+car.look*p[15]+vec3(0,p[16],0)
    local b=c+right*p[17]+car.look*p[18]+vec3(0,p[19],0)
    camera.transform.position:set(a)
    camera.transform.look:set((b-a):normalize())
    camera.transform.up:set(0,1,0)
    camera.fov=p[20];camera.dofFactor=0
  end
end
-- Standard CSP control path for a second check without instrumenting the car.
-- This app is enabled only in the isolated local lab above.
local controller=nil
local function userInput()
  local c=ac.getCar(0)
  if p[30]==1 then
    controller=controller or ac.overrideCarControls(0)
    if controller then
      controller.gas=p[31]
      controller.brake=p[32]
      controller.steer=p[33]
      if p[34]~=0 then
        if p[34]>0 then controller.gearUp=true else controller.gearDown=true end
        p[34]=0
      end
      controller.requestedGearIndex=p[35]
      p[37]=1
    end
  elseif controller then
    controller.steer=math.huge
    controller.gas=0;controller.brake=0;controller.requestedGearIndex=0
  end
  p[40]=c.speedKmh;p[41]=c.rpm;p[42]=c.gear;p[43]=c.gas;p[44]=c.brake;p[45]=c.steer
  p[46]=c.position.x;p[47]=c.position.z
  local ph=ac.getCarPhysics(0)
  if ph then
    p[48]=ph.scriptControllerInputs[16];p[49]=ph.scriptControllerInputs[17]
    p[50]=ph.scriptControllerInputs[18];p[51]=ph.scriptControllerInputs[19];p[52]=ph.scriptControllerInputs[20]
    p[53]=c.steerTorque or 0
    p[62]=ph.scriptControllerInputs[21]
    for i=0,3 do
      p[54+i]=ph.scriptControllerInputs[3*i+1]
      p[58+i]=ph.scriptControllerInputs[12+i]
    end
  end
end
function script.update(dt)
  if not enabled then return end
  relay()
  userInput()
  cameraStep()
  ctr=ctr+1
  p[0]=2741;p[1]=ctr;p[2]=sim.isInMainMenu and 1 or 0
  p[3]=sim.isPaused and 1 or 0;p[4]=sim.isSessionStarted and 1 or 0
  p[5]=sim.currentSessionTime;p[6]=ac.getCar(0).speedKmh
  t=t+math.max(.005,dt)
  if p[10]==9 then
    p[10]=0
    p[21]=1
    ac.tryToOpenRaceMenu('setup')
  elseif p[10]==10 then
    p[10]=0
    ac.tryToTeleportToPits()
  elseif p[10]==11 then
    p[10]=0
    ac.log("B27 setup editable "..tostring(ac.isSetupAvailableToEdit()))
    for _,it in ipairs(ac.getSetupSpinners()) do
      ac.log("B27 spinner "..it.name.." "..it.label.." "..it.value.." ro="..tostring(it.readOnly))
    end
  elseif p[10]==12 then
    p[10]=0
    local keys={'B27_PEDAL_MODE','B27_MATCH','B27_PAIRING'}
    for i,id in ipairs(keys) do
      local key=p[28]==1 and ('CUSTOM_SCRIPT_ITEM_'..(i-1)) or id
      p[24+i]=ac.setSetupSpinnerValue(key,p[21+i]) and 1 or 0
    end
  elseif p[10]==2 then
    p[10]=0;t=0;ac.tryToRestartSession()
  elseif p[10]==3 then
    p[10]=0;release();ac.setCurrentCamera(p[11])
  elseif p[10]==4 then
    p[10]=0;ac.trySimKeyPressCommand('PAUSE')
  elseif p[10]==5 then
    p[10]=0;ac.trySimKeyPressCommand('EXIT')
  elseif t>.7 and sim.isInMainMenu and p[10]~=-1 and p[21]==0 then
    t=0; local ok=ac.tryToStart(true)
    p[7]=ok and 1 or 0;p[8]=p[8]+1
    if p[8]<4 then ac.log('B27 session drive '..tostring(ok)) end
  end
end
