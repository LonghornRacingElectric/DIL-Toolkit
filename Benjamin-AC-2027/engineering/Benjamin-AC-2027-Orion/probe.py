"""Record the parameters set on CSP audio events in a temporary copy, never a release."""
import sys,shutil
from stage import TMP,APPNAME,app_for,verify_physics,replace,files,sha,put
from pathlib import Path

INSTRUMENT="""
  probeT = probeT + dt
  if probeT - probePrev >= .010 and sim.isSessionStarted and active then
    if probePrev==0 or math.floor(probePrev/4)<math.floor(probeT/4) then
      for _,key in ipairs({'main','carComponents','engine','transmission','opponents','surfaces','track','weather'}) do
        ac.log('B27LEVEL '..key..' '..ac.getAudioVolume(key)..' '..ac.getAudioVolume(key,0))
      end
    end
    probePrev=probeT
    local words={'B27SOUND',string.format('%.6f,%.6f,%.5f,%.6f,%.6f,%.6f,%.6f',
          probeT,sim.currentSessionTime,state.rpm,state.speedKmh,effort,state.gas,state.brake)}
    for j=1,7 do
      local event=channels[j]
      words[#words+1]=string.format('%.7f,%.7f,%.5f,%.5f,%d,%d',
          event.volume,event.pitch,event:getTimelinePosition(),event:getDuration(),
          event:isPlaying() and 1 or 0,event:isWithinRange() and 1 or 0)
    end
    ac.log(table.concat(words,','))
  end
"""

def probe(src,dest):
    assert src.is_dir() and not dest.exists() and dest.resolve().parent==TMP.resolve()
    verify_physics(src)
    shutil.copytree(src,dest)
    shutil.copytree(app_for(src),app_for(dest))
    fn=app_for(dest)/(APPNAME+'.lua')
    code=replace(fn.read_text(encoding='utf8'),'local function audio(dt)','local probeT, probePrev=0,0\nlocal function audio(dt)')
    code=replace(code,'  if not printed and speed>1200 then',INSTRUMENT+'\n  if not printed and speed>1200 then')
    put(fn,code)
    before=files(src);after=files(dest)
    assert before==after
    verify_physics(dest)

if __name__=='__main__':probe(TMP/sys.argv[1],TMP/sys.argv[2])
