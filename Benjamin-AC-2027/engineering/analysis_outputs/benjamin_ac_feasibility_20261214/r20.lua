-- Offline MF5.2 feasibility kernel for the frozen 43075 R20 road coefficients.
-- No Assetto Corsa calls. p already contains the four scaled road coefficients.
-- Wheel coordinates are +forward, +left, +up. SI units. Positive k drives.
-- Only wrenches and an optional transient state update are implemented.
local atan, tan, exp, sqrt, sin, cos = math.atan, math.tan, math.exp, math.sqrt, math.sin, math.cos
local min, max, abs, pi = math.min, math.max, math.abs, math.pi
local tiny = 1e-8

local function sign(q)
  if q < 0 then return -1 elseif q > 0 then return 1 end
  return 0
end

local function angle(q, e)
  return atan(q - e*(q - atan(q)))
end

local function weight(s, offset, b, c, e)
  return cos(c*angle(b*(s+offset),e)) / cos(c*angle(b*offset,e))
end

local function equiv(a, t2)
  local t = tan(a)
  return sign(a)*atan(sqrt(t*t+t2))
end

local function new(p)
  assert(p.FNOMIN > 0 and p.LFZO > 0 and p.FZMIN > 0 and p.PTY2 > 0)
  local r, n, n0 = p.UNLOADED_RADIUS, p.FNOMIN, p.FNOMIN*p.LFZO
  local cx, cy = p.PCX1*p.LCX, p.PCY1*p.LCY
  local slope = p.LMUY == 0 and 0 or p.LKY/p.LMUY
  local function force(load, a, k, g, speed)
    if load <= .001 then return 0,0,0,0,0 end
    local f = max(load,p.FZMIN)
    local fade = load/f
    local d = (f-n0)/n0
    local ix, iy, iz = g*p.LGAX, g*p.LGAY, g*p.LGAZ
    local dx = f*(p.PDX1+p.PDX2*d)*(1-p.PDX3*ix*ix)*p.LMUX
    local dy = f*(p.PDY1+p.PDY2*d)*(1-p.PDY3*iy*iy)*p.LMUY
    local kx = f*(p.PKX1+p.PKX2*d)*exp(p.PKX3*d)*p.LKX
    local ky = p.PKY1*n0*sin(2*atan(f/(p.PKY2*n0)))*(1-p.PKY3*abs(iy))*p.LKY
    local bx, by = kx/(cx*dx+tiny), ky/(cy*dy+tiny)
    local hx = (p.PHX1+p.PHX2*d)*p.LHX
    local hy = (p.PHY1+p.PHY2*d)*p.LHY+p.PHY3*iy
    local sx, sy = k+hx, a+hy
    local vx = f*(p.PVX1+p.PVX2*d)*p.LVX*p.LMUX
    local vy = f*((p.PVY1+p.PVY2*d)*p.LVY+(p.PVY3+p.PVY4*d)*iy)*p.LMUY
    local ex = min(1,(p.PEX1+p.PEX2*d+p.PEX3*d*d)*(1-p.PEX4*sign(sx))*p.LEX)
    local ey = min(1,(p.PEY1+p.PEY2*d)*(1-(p.PEY3+p.PEY4*iy)*sign(sy))*p.LEY)
    local fx0 = dx*sin(cx*angle(bx*sx,ex))+vx
    local fy0 = dy*sin(cy*angle(by*sy,ey))+vy
    local gx = weight(a,p.RHX1,p.RBX1*cos(atan(p.RBX2*k))*p.LXAL,p.RCX1,p.REX1+p.REX2*d)
    local gy = weight(k,p.RHY1+p.RHY2*d,p.RBY1*cos(atan(p.RBY2*(a-p.RBY3)))*p.LYKA,
                      p.RCY1,p.REY1+p.REY2*d)
    local shift = dy*(p.RVY1+p.RVY2*d+p.RVY3*g)*cos(atan(p.RVY4*a))
                  *sin(p.RVY5*atan(p.RVY6*k))*p.LVYKA
    local fx, fy = fx0*gx, fy0*gy+shift
    local mx = r*f*(p.QSX1*p.LVMX+(p.QSX3*fy/n-p.QSX2*g)*p.LMX)
    local my
    if abs(p.QSY1) <= tiny and abs(p.QSY2) <= tiny then
      my = r*(vx+kx*hx)
    else
      local q = speed/max(tiny,abs(p.LONGVL))
      my = r*f*p.LMY*(p.QSY1+p.QSY2*fx/n+p.QSY3*abs(q)+p.QSY4*q*q*q*q)
    end
    local dt = f*(p.QDZ1+p.QDZ2*d)*(1+p.QDZ3*iz+p.QDZ4*iz*iz)*(r/n)*p.LTR
    local bt = (p.QBZ1+p.QBZ2*d+p.QBZ3*d*d)*(1+p.QBZ4*iz+p.QBZ5*abs(iz))*slope
    local at = a+p.QHZ1+p.QHZ2*d+(p.QHZ3+p.QHZ4*d)*iz
    local et = min(1,(p.QEZ1+p.QEZ2*d+p.QEZ3*d*d)
                   *(1+(p.QEZ4+p.QEZ5*iz)*(2/pi)*atan(bt*p.QCZ1*at)))
    local h = kx*k/(ky+tiny)
    local trail = dt*cos(p.QCZ1*angle(bt*equiv(at,h*h),et))*cos(a)
    local ar = a+hy+vy/(ky+tiny)
    local dr = f*((p.QDZ6+p.QDZ7*d)*p.LRES+(p.QDZ8+p.QDZ9*d)*iz)*r*p.LMUY
    local br = p.QBZ9*slope+p.QBZ10*by*cy
    local residual = dr*cos(atan(br*equiv(ar,h*h)))*cos(a)
    local arm = r*p.LS*(p.SSZ1+p.SSZ2*fy/n+(p.SSZ3+p.SSZ4*d)*g)
    local mz = -trail*(fy-shift)+residual+arm*fx
    return fade*fx, -fade*fy, fade*mx, -fade*my, -fade*mz
  end

  -- BobLib TransientSlip.mo for positive PTX1, PTY1 and PTY2. This is optional.
  -- Never filter an already relaxed slip measurement. Update from raw kinematics.
  local function lengths(f, g)
    f = max(.001,f)
    local d = (f-n0)/n0
    local sx = f*(p.PTX1+p.PTX2*d)*exp(-p.PTX3*d)*r/n*p.LSGKP
    local sy = p.PTY1*sin(2*atan(f/(p.PTY2*n0)))*(1-p.PKY3*abs(g))*r*p.LFZO*p.LSGAL
    return max(.0001,sx),max(.0001,sy)
  end
  local function advance(u,v,dt,f,vx,vy,omega,g)
    local sx,sy = lengths(f,g)
    local vxeff = sqrt(vx*vx+.25)
    local ue,ve = sx*(r*omega-vx)/vxeff, -sy*vy/vxeff
    if u == nil then u,v = ue,ve end
    -- Exact state advance for piecewise constant hub speeds, load and camber.
    u = ue+(u-ue)*exp(-dt*vxeff/sx)
    v = ve+(v-ve)*exp(-dt*vxeff/sy)
    return u,v,max(-1.2,min(1.2,atan(v/sy))),max(-2,min(2,u/sx))
  end
  return {force=force,lengths=lengths,advance=advance}
end
return new
