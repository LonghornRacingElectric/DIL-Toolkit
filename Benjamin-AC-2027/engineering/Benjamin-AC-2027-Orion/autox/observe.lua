-- Keep the input clock, chassis state and four tire channels in a single snapshot.
local function observe()
  local c=ac.getCar(0)
  local ph=ac.getCarPhysics(0)
  if not ph then return end
  local k=100000+(ctr%4096)*64
  q[k]=ctr;q[k+1]=sim.currentSessionTime;q[k+2]=c.timestamp
  q[k+3]=c.position.x;q[k+4]=c.position.y;q[k+5]=c.position.z
  q[k+6]=c.look.x;q[k+7]=c.look.z
  q[k+8]=c.speedKmh;q[k+9]=c.rpm;q[k+10]=c.gear
  q[k+11]=c.localVelocity.x;q[k+12]=c.localVelocity.z
  q[k+13]=-c.localAngularVelocity.y;q[k+14]=c.steer
  q[k+15]=c.gas;q[k+16]=c.brake;q[k+17]=c.wheelsOutside
  q[k+18]=p[49];q[k+19]=p[50];q[k+20]=p[52];q[k+21]=p[62]
  q[k+22]=q[125];q[k+23]=p[33];q[k+24]=c.isInPitlane and 1 or 0
  q[k+25]=c.velocity.x;q[k+26]=c.velocity.z
  q[k+27]=c.steerTorque or 0
  for i=0,3 do
    local w=c.wheels[i]
    q[k+28+i]=ph.scriptControllerInputs[3*i]
    q[k+32+i]=ph.scriptControllerInputs[3*i+1]
    q[k+36+i]=ph.scriptControllerInputs[12+i]
    q[k+40+i]=w.load
    q[k+44+i]=ph.scriptControllerInputs[22+i]
    q[k+48+i]=w.contactPoint.x;q[k+52+i]=w.contactPoint.z
    q[k+56+i]=w.angularSpeed
  end
  q[k+60]=c.isInPit and 1 or 0
  q[k+61]=c.collisionDepth or 0
  q[k+62]=p[31];q[k+63]=p[32]
  q[600]=ctr
end
