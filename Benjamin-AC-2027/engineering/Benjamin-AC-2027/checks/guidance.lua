-- Isolated rig extension, included ONLY in the steering and model-sensitivity runs.
-- The 'lane' controller can see only the car's own pose and speed. No trajectory feed.
local guidedHand=0
local previousTag=0
local forceOriginal=r20.force
local lockOriginal=lock
local reducedTrim=false
local function supplemental(p,dt)
  reducedTrim=p[33]==2
  if p[33]~=1 or p[10]~=4 then guidedHand=0;return end
  if cmdDrive~=previousTag then guidedHand=0;previousTag=cmdDrive end
  -- On the pad the car spawns at (0,0) and faces +Z. +X is driver left.
  local L=math.max(4,.42*W.speedKmh/3.6)
  local u=W.look.x/math.max(.5,math.sqrt(W.look.x^2+W.look.z^2))
  local demand=clip(-2*1.5494*4.22694*180/math.pi*(W.position.x/L+u)/L,15)
  W.steer=-guidedHand/120
  guidedHand=guidedHand+(demand-guidedHand)*(1-math.exp(-dt/.065))
end
-- For a separate steady-state sensitivity only, remove the effects added
-- to the original force-only reduced equations. This is not a driver mode.
lock=function(dw,t,h)
  return reducedTrim and 0 or lockOriginal(dw,t,h)
end
r20.force=function(...)
  if not reducedTrim then return forceOriginal(...) end
  local fx,fy,mx,my=forceOriginal(...)
  return fx,fy,mx,my,0
end
