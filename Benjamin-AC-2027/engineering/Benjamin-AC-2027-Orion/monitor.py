"""Exercise the actual Lua mixer against the earlier Benjamin telemetry.
Only CSP I/O is stubbed. The output is a dry monitor without reverb/doppler or game buses."""
from pathlib import Path
import numpy as np
import json,math
from scipy.io import wavfile
from scipy.signal import resample_poly
import lupa
from cad import HERE,BASE,TMP
from common import V
from source_audio import RATE
from samples import db

def runtime(path):
    lua=lupa.LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
    sim={isPaused=false,isInMainMenu=false}
    script={}
    ac={}
    state={rpm=0,gas=0,brake=0,speedKmh=0,isCameraOnBoard=true}
    ph={scriptControllerInputs={[17]=0}}
    index=0
    path=''
    ac={AudioEvent={},AudioChannel={CarComponents=3},INIConfig={}}
    ac.FolderID={ContentCars='.',Cfg='.'}
    function ac.INIConfig.load(path) return {get=function(self,section,key,default) return default end} end
    function ac.getCarID(i) return 'lhre_benjamin27_r20' end
    function ac.getCar(i) return state end
    function ac.getFolder(id) return '' end
    function ac.getCarPhysics(i) return ph end
    function ac.getSim() return sim end
    function ac.log(s) end
    state.position=0;state.velocity=0;state.look=1;state.up=1
    function ac.AudioEvent.fromFile(p,r)
      local e={params=p}
      function e:setVolumeChannel(t) self.bus=t end
      function e:start() self.playing=true end
      function e:setPosition(p) self.pos=p end
      function e:isPlaying() return self.playing end
      function e:isValid() return true end
      return e
    end
    """)
    mix=path.read_text(encoding='utf8')
    fn,evt=lua.execute(mix+'\nreturn audio,channels\n')
    return lua,fn,evt


def run(path,folder,schedule,dt,pre=''):
    lua,fn,evt=runtime(path)
    tab=lua.globals();times=np.arange(0.,schedule[-1,0],dt)
    data=np.array([np.interp(times,schedule[:,0],p)for p in schedule.T[1:]]).T
    gains=[];ratios=[]
    for rpm,gas,brake,speed,tq in data:
        tab.state.rpm=float(rpm)
        tab.state.gas=float(gas)
        tab.state.brake=float(brake)
        tab.state.speedKmh=float(speed)
        tab.ph.scriptControllerInputs[17]=float(tq)
        fn(dt)
        gains.append([evt[j+1].volume for j in range(len(evt))])
        ratios.append([evt[j+1].pitch for j in range(len(evt))])
    tab.sim.isPaused=True;fn(dt)
    assert all(evt[i+1].volume==0 for i in range(len(evt)))
    tab.sim.isPaused=False;tab.sim.isInMainMenu=True;fn(dt)
    assert all(evt[i+1].volume==0 for i in range(len(evt)))
    vol=np.array(gains);pitch=np.array(ratios)
    assert np.all((vol>=0)&(vol<1.)) and np.all((pitch>0)&(pitch<=2.))
    assert len(evt)==7 and np.all(vol.max(axis=0)>0.025)
    sec=np.arange(round(schedule[-1,0]*RATE))/RATE
    z=np.zeros_like(sec)
    peaks={}
    for j,(vs,ps) in enumerate(zip(vol.T,pitch.T)):
        e=evt[j+1]
        assert e.params.loop and e.params.use3D and e.bus==3
        fname=Path(e.params.filename).name
        fs,y=wavfile.read(folder/fname)
        assert fs==RATE and y.dtype=='int16' and y.ndim==1
        pitch_curve=np.interp(sec,times,ps)
        volume=np.interp(sec,times,vs)
        # Playback phase continues at zero gain, as in the Lua controller.
        q=np.cumsum(pitch_curve)%len(y)
        v=np.interp(q,np.arange(len(y)+1),np.r_[y,y[0]].astype(float)/32768.)
        z+=v*volume
        peaks[fname]=dict(max_volume=float(volume.max()),max_pitch=float(pitch_curve.max()),min_pitch=float(pitch_curve.min()))
    return z,peaks,vol,pitch


def measured():
    csv=BASE/'results/runs/final/long.csv'
    fields='time_s rpm gas brake speed_mps torque_Nm'.split()
    d=np.genfromtxt(csv,delimiter=',',names=True,usecols=fields)
    x=np.stack([d[k]for k in fields],axis=1)
    x[:,0]+=.5
    x[:,4]*=3.6
    x[:,5]/=V['driveline']['pDriveline']['finalDriveRatio']
    return x


def test(path=HERE/'orion_audio.lua',folder=TMP/'samples'):
    # Replay the original straight and a separate constant-speed throttle handoff test.
    x=measured()
    hold=np.array([[0,1,0,0,0,0],[.5,1,0,0,0,0],[2.5,1590,.78,0,35,156],
        [3.9,1590,.24,0,35,47],[4.5,1920,.35,0,43,75],[6.,1920,.70,0,43,145],
        [6.05,1920,0,0,43,0],[7.0,1920,0,0,43,0],[8.3,3250,1,0,71,200],
        [9,3250,.44,0,71,99],[10,5300,.92,0,113,130],[11,6320,1,0,135,109],
        [11.2,6310,0,.4,135,0],[13,2750,0,.4,61,0],[14.5,1,0,.4,0,0],[15,1,0,0,0,0]])
    reports={}
    for key,table in [('straight',x),('control',hold)]:
        z,m,vol,ps=run(path,folder,table,1/120)
        assert np.isfinite(z).all() and np.max(np.abs(z))<.99
        headroom=abs(resample_poly(z,4,1)).max()
        assert headroom<.995
        sec=z[:len(z)//RATE*RATE].reshape(-1,RATE)
        rep=dict(true_peak_dbfs=float(db(headroom)),rms_dbfs=float(db(np.mean(z*z)**.5)),channel_limits=m,
                 active_controls=int((vol.max(0)>.05).sum()),seconds=len(z)/RATE,
                 rms_per_second=db((sec**2).mean(1)**.5).round(2).tolist())
        reports[key]=rep
        print(key,round(rep['true_peak_dbfs'],2),round(rep['rms_dbfs'],2),rep['rms_per_second'])
        # Edge fades on the monitor only. The AC samples are continuous loops.
        count=int(.065*RATE)
        z[:count]*=np.linspace(0,1,count);z[-count:]*=np.linspace(1,0,count)
        wavfile.write(TMP/(key+'.wav'),RATE,np.rint(z*32767).astype('<i2'))
    (TMP/'monitor.json').write_text(json.dumps(reports,indent=2))
    return reports

if __name__=='__main__':test()
