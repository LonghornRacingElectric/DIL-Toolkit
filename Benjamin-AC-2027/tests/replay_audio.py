"""Replay observed brake-overlap telemetry through the packaged audio mixer.

Usage: python tests/replay_audio.py ZIP drive.csv (requires lupa).
Reports mixer commands, independent of device output and sample acoustics.
"""
import csv
import sys
import zipfile
from lupa import luajit21

with zipfile.ZipFile(sys.argv[1]) as z:
    app, = [n for n in z.namelist() if n.endswith("/Benjamin27Audio.lua")]
    source = z.read(app).decode()
lua = luajit21.LuaRuntime(unpack_returned_tuples=True)
update = lua.execute("""
local noop=function() end
local c={position=0,look=0,up=0,velocity=0,isCameraOnBoard=true,gear=1}
local inputs={[26]=27,[20]=1}
local events={}
local ac={
  getCarID=function() return 'lhre_benjamin27_r20' end,
  getCar=function() return c end,
  getCarPhysics=function() return {scriptControllerInputs=inputs} end,
  getSim=function() return {} end,
  getFolder=function() return '' end, FolderID={}, AudioChannel={}, log=noop,
  INIConfig={load=function() return {get=function(_,_,_,d) return d end} end},
  AudioEvent={fromFile=function()
    local e={setPosition=noop,setVolumeChannel=noop,start=noop,
       isValid=function() return true end,isPlaying=function() return true end}
    table.insert(events,e)
    return e
  end}
}
local script={}
""" + source + """
return function(dt,kmh,rpm,gas,brake,tq)
  c.speedKmh,c.rpm,c.gas,c.brake,inputs[17]=kmh,rpm,gas,brake,tq
  script.update(dt)
  return speed,math.max(events[1].volume,events[2].volume,events[3].volume,
                       events[4].volume,events[5].volume)
end
""")
last = lift = None
tail = []
with open(sys.argv[2], newline="") as f:
    for row in csv.DictReader(f):
        t, v, rpm, gas, brake, torque = [float(row[k]) for k in
            ("sim_ms", "kmh", "rpm", "gas", "brake", "motor_Nm")]
        speed, gain = update(.016 if last is None else (t-last)/1000, v, rpm, gas, brake, torque)
        last = t
        if gas < .01 and brake > .95:
            if lift is None:
                lift = t
            if t-lift >= 500:
                tail.append((speed, gain))
assert len(tail) > 10
print("Peak audio RPM and motor gain 0.5 s after lift through brake release:",
      round(max(x for x, _ in tail), 1), round(max(y for _, y in tail), 4))
assert max(y for _, y in tail) == 0, "Stationary motor sound returned after lift"
