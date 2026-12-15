-- Fixed heading along the first exit. This view preserves chassis rotation.
local upAX=vec3(0,1,0)
local directAX=vec3(0.478,0,-0.878):normalize()
local function exitCamera(dt,c)
  if not camera then return end
  local at=c.position
  local eye=at-directAX*4.2+upAX*7.55
  local focus=at+directAX*.36
  if q[210]==4 then
    eye=vec3(-70.8,1.48,116.4)
    focus=at+upAX*.22
  end
  camera.transform.position:set(eye)
  camera.transform.look:set((focus-eye):normalize())
  camera.transform.up:set(upAX)
  camera.fov=q[210]==3 and 32.5 or math.max(7,math.min(49,152/(focus-eye):length()))
  camera.dofFactor=0
end
