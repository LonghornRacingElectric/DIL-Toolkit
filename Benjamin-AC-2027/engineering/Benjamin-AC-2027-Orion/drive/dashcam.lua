-- Data shared only with the local filming process in offline practice.
local q=mm.x
local lx=nil
local pictureStart=0
local emitted=0
local tick=-1
local yawBasis=nil
local yBase=nil
local up=vec3(0,1,0)
local function loadRoute()
  if not ac.hasTrackSpline() then return end
  local n=math.floor(sim.trackLengthM*2)
  if n<1000 or n>20000 then return end
  for i=0,n-1 do
    local xyz=ac.trackProgressToWorldCoordinate(i/n)
    local side=ac.getTrackAISplineSides(i/n)
    local k=300000+5*i
    q[k]=xyz.x; q[k+1]=xyz.y; q[k+2]=xyz.z
    q[k+3]=side.x; q[k+4]=side.y
  end
  q[101]=sim.trackLengthM; q[102]=n; q[100]=677
end
local function pixels()
  local seconds=sim.currentSessionTime*.001
  if not lx then
    local size=ui.imageSize('dynamic::screen')
    q[122]=size.x;q[123]=size.y
    if size.x<200 then return end
    lx={}
    for j=0,11 do
      local out=ui.ExtraCanvas(size,1,render.AntialiasingMode.None,render.TextureFormat.R8G8B8A8.UNorm,render.TextureFlags.Shared)
      local handle=tonumber(out:sharedHandle(true))
      q[50000+j*2]=handle%65536
      q[50001+j*2]=math.floor(handle/65536)
      lx[j]=out
    end
    q[124]=12
    pictureStart=seconds
  end
  if q[121]<2 then return end
  local at=math.floor((seconds-pictureStart)*math.max(10,q[128])+.00001)
  if at<=tick then return end
  tick=at
  local ix=emitted%12
  lx[ix]:copyFrom('dynamic::screen')
  emitted=emitted+1
  local j=50100+8*ix
  q[j]=emitted;q[j+1]=sim.currentSessionTime;q[j+2]=ctr;q[j+3]=at
  q[j+4]=ac.getCar(0).speedKmh;q[j+5]=ac.getCar(0).rpm
  q[j+6]=ac.getCar(0).splinePosition;q[j+7]=ac.getCar(0).steer
  q[125]=emitted
end

-- Extra angles are separate takes used only in the short edit.
local beauty={
  {-1.3,6.6,{3.16,3.69,1.03,0,.29,.25,31.5,.043},{1.14,4.26,.56,0,.28,.21,30,.047}},
  {6.6,12.7,{-2.51,-3.45,.84,0,.28,.26,33,.065},{-.86,-3.86,1.86,0,.40,.25,35.5,.095}},
  {12.7,18.2,{-3.87,2.48,.77,0,.25,.30,32,.061},{-1.99,4.42,1.32,0,.21,.27,29.5,.05}},
  {18.2,26.9,{1.47,4.40,.71,0,.33,.22,29.6,.05},{4.14,2.37,1.27,0,.37,.27,31.5,.06}},
  {26.9,31.2,{-3.32,-2.8,1.3,0,.31,.26,33.8,.05},{-1.85,-3.53,.57,0,.34,.15,32.4,.05}},
  {31.2,34.4,{-.84,4.35,.42,0,.25,.26,27,.04},{-1.23,4.01,.7,0,.26,.25,29,.04}},
  {34.4,41.2,{.9,-4.36,5.98,0,1.38,.08,43,.14},{-2.73,-3.65,3.06,0,.48,.19,39,.16}},
  {41.2,47.6,{-3.33,2.96,.90,0,.30,.25,32.8,.05},{-1.21,4.42,.45,0,.29,.20,27,.05}},
  {47.6,55.0,{3.0,-2.93,.65,0,.22,.27,34,.06},{.2,-5.66,2.65,0,1.26,.22,34,.17}}
}
local function extraAngle()
  local t=q[220]>0 and .001*(sim.currentSessionTime-q[220]) or -1.3
  for i,a in ipairs(beauty) do
    if t<a[2] then
      local w=math.max(0,math.min(1,(t-a[1])/(a[2]-a[1])))
      w=w*w*(3-2*w)
      for j=1,8 do q[210+j]=a[3][j]+(a[4][j]-a[3][j])*w end
      return
    end
  end
end

-- Follow in the horizontal plane. Bank and suspension movement stay visible.
local function dolly(dt,c)
  if not camera or q[210]<1 then return end
  if q[210]==2 then extraAngle() end
  local direct=vec3(c.look.x,0,c.look.z):normalize()
  local smooth=1-math.exp(-math.min(.08,dt)/math.max(.006,q[218]))
  if not yawBasis then yawBasis=direct:clone();yBase=c.position.y end
  yawBasis:set((yawBasis*(1-smooth)+direct*smooth):normalize())
  yBase=yBase+(c.position.y-yBase)*(1-math.exp(-math.min(.08,dt)*21))
  local right=vec3(-yawBasis.z,0,yawBasis.x)
  local point=vec3(c.position.x,yBase,c.position.z)
  local eye=point+right*q[211]+yawBasis*q[212]+up*q[213]
  local target=point+direct*q[215]+vec3(-direct.z,0,direct.x)*q[214]+up*q[216]
  local forward=(target-eye):normalize()
  camera.transform.position:set(eye)
  camera.transform.look:set(forward)
  camera.transform.up:set(up)
  camera.fov=q[217];camera.dofFactor=0
end

local function film(dt)
  if q[100]~=677 then loadRoute() end
  local c=ac.getCar(0)
  dolly(dt,c)
  q[103]=c.isInPitlane and 1 or 0; q[104]=c.isInPit and 1 or 0
  q[105]=c.position.x;q[106]=c.position.y;q[107]=c.position.z
  q[108]=c.look.x;q[109]=c.look.y;q[110]=c.look.z
  q[111]=c.velocity.x;q[112]=c.velocity.y;q[113]=c.velocity.z
  q[114]=c.splinePosition; q[115]=c.wheelsOutside
  q[116]=c.localAngularVelocity.y
  q[117]=c.localVelocity.x
  q[118]=c.localVelocity.z
  q[119]=c.timestamp
  if q[121]>0 then
    local ok,err=pcall(pixels)
    if not ok then
      ac.log('B27 visual error '..tostring(err))
      q[121]=-1
    end
  end
end
