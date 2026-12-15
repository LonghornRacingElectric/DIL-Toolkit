"""Temporary, local, offline AC graphics and sound-event check. No hardware controls."""
from stage import *
import os,time,subprocess,contextlib,mmap,uuid
import numpy as np
from pathlib import Path

sys.path.insert(0,str(BASE/'checks'))
os.environ['BB_TMP']=str(TMP/'qa')
import session as s
from common import dump
from PIL import Image
s.LOG.mkdir(exist_ok=True)
BENCH=HERE/'checks'
UIKEY='B27_Session_41'
RIG_ADD="""
  local pos=900000+(ctr%24000)*6
  mm.x[pos]=ctr
  mm.x[pos+1]=dt
  mm.x[pos+2]=sim.fps
  mm.x[pos+3]=ac.getCar(0).isCameraOnBoard and 1 or 0
  mm.x[pos+4]=ac.getCar(0).speedKmh
  mm.x[pos+5]=ac.getCar(0).rpm
"""
def guard(path,base):
    assert path.resolve().parent==base.resolve() and path.name not in ('.','..')
    assert not path.is_symlink() and not path.is_junction(),path


def safe_copy(src,dst):
    assert not dst.exists()
    shutil.copytree(src,dst)
    assert files(src)==files(dst)


def app():
    s.APP.mkdir(parents=True,exist_ok=False)
    bench=s.APP_LUA.read_text(encoding='utf8')
    bench=replace(bench,'  ctr=ctr+1','  ctr=ctr+1\n'+RIG_ADD)
    bench+='\nfunction script.windowMain(dt) ui.text("B27 local QA") end\n'
    put(s.APP/s.APP_LUA.name,bench)
    ini(s.APP/'manifest.ini',{'ABOUT':dict(NAME='Benjamin Session Rig',AUTHOR='LHRe',VERSION='1.1',DESCRIPTION='Local test'),
          'CORE':dict(LAZY='NONE',BACKGROUND='LUA'),'WINDOW_0':dict(ID='bench',NAME='Benjamin Lab',FUNCTION_MAIN='windowMain',SIZE=[120,60])})


def gpu():
    # Sample outside the timed interval only. No list of other processes.
    query=['name','memory.total','memory.used','utilization.gpu','power.draw','pstate','clocks.sm']
    if not shutil.which('nvidia-smi'):return {}
    data=subprocess.run(['nvidia-smi','--query-gpu='+','.join(query),'--format=csv,noheader,nounits'],
        capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)
    if data.returncode:return {}
    return dict(zip(query,data.stdout.strip().splitlines()[0].split(', ')))

def process_memory(cr):
    # Query Windows for the test child's local and shared GPU use. No unrelated process list.
    if os.name!='nt' or not shutil.which('powershell.exe'):return
    pid=int(s.read()['pid'])
    command=("Get-CimInstance -ClassName Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory "
       f"-Filter \"Name LIKE 'pid_{pid}_%'\" | Select-Object DedicatedUsage,SharedUsage,TotalCommitted | ConvertTo-Json -Compress")
    proc=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],
        capture_output=True,timeout=10,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
    if proc.returncode==0 and proc.stdout.strip():
        data=json.loads(proc.stdout)
        if isinstance(data,list):data=max(data,key=lambda m:m['TotalCommitted'])
        dump(cr/'acs_memory.json',data)

def setup(src,cr):
    """Keep an untouched on-disk backup until all temporary tests have closed."""
    for folder,base in [(s.DEST,s.GAME/'content/cars'),(s.ROAD,s.GAME/'content/tracks'),(s.APP,s.GAME/'apps/lua')]:
        guard(folder,base)
    assert not s.sessions() and not s.APP.exists()
    assert files(s.ROAD)==files(SOURCE/'tracks'/PAD)
    before=files(s.DEST)
    assert before==files(ORIGINAL) or ((HERE/'out/assettocorsa/content/cars'/ID).is_dir() and before==files(HERE/'out/assettocorsa/content/cars'/ID))
    verify_physics(src)
    x=s.backup(driver=True,clean=True)
    safe=Path(x['backup'])
    x.update(car_before=before,source=str(src))
    dump(s.SESSION,x)
    return safe


@contextlib.contextmanager
def trial(src,cr):
    liveaudio=s.GAME/'apps/lua'/APPNAME
    knownaudio=HERE/'out/assettocorsa/apps/lua'/APPNAME
    guard(liveaudio,s.GAME/'apps/lua')
    if liveaudio.exists():
        assert knownaudio.is_dir() and files(liveaudio)==files(knownaudio)
    installed=src.resolve()==s.DEST.resolve()
    audio=liveaudio if installed else app_for(src)
    if 'extension/orion_low.wav' in files(src):assert audio.is_dir()
    safe=setup(src,cr)
    lab=None
    swapped=False
    try:
        if not installed:
            if liveaudio.exists():liveaudio.rename(safe/'saved-audio')
            if audio.exists():
                safe_copy(audio,safe/'trial-audio')
                (safe/'trial-audio').rename(liveaudio)
                swapped=True
            safe_copy(src,safe/'trial')
            assert not s.sessions()
            s.DEST.rename(safe/'original')
            (safe/'trial').rename(s.DEST)
        assert files(s.DEST)==files(src)
        app()
        s.config()
        cfg=s.DOC/'cfg/video.ini'
        vv=ini_read(cfg)
        if '--profile' in sys.argv:
            vv=ini_read(safe/'cfg/video.ini')
            vv['CAMERA']['MODE']='DEFAULT'
            vv['VIDEO'].update(WIDTH=int(os.environ['BB_WIDTH']),HEIGHT=int(os.environ['BB_HEIGHT']),FULLSCREEN=0,VSYNC=0)
        vv['VIDEO'].update(AASAMPLES=int(os.getenv('OR_MSAA','8')),FPS_CAP_MS=0)
        ini(cfg,vv)
        shutil.copyfile(cfg,cr/'test_video.ini')
        dump(cr/'before.json',gpu())
        assert ini_read(s.DOC/'cfg/race.ini')['REMOTE']['ACTIVE']=='0'
        assert ini_read(s.DOC/'cfg/audio.ini')['LEVELS']['MASTER']=='0'
        assert ini_read(s.DOC/'cfg/controls.ini')['STEER']['FF_GAIN']=='0'
        if '--listen' in sys.argv:
            # In-game test mix only, never adjust Windows audio endpoints.
            # Respect player mute and keep the isolated diagnostic quieter than the saved profile.
            original=ini_read(safe/'cfg/audio.ini')
            level=original['LEVELS']
            assert min(float(level[k])for k in ('MASTER','ENGINE'))>0
            sound=ini_read(s.DOC/'cfg/audio.ini')
            sound['HEADER']=original['HEADER']
            for k in ('MASTER','ENGINE','TRANSMISSION'):
                sound['LEVELS'][k]=min(.30 if k=='MASTER' else 1.,float(level.get(k,1.)))
            for k in ('TYRES','WIND','DIRT_BOTTOM','BRAKES','UISOUNDS','SURFACES'):
                sound['LEVELS'][k]=min(.04,float(level.get(k,0.))) if '--road' in sys.argv else 0.
            sound['LEVELS_EXT']={k:'0' for k in ('WEATHER','TRACK','WIPERS','CAR_COMPONENTS')}
            if '--mix' in sys.argv:
                for k in ('OPPONENTS','TYRES','WIND','DIRT_BOTTOM','BRAKES','SURFACES'):
                    sound['LEVELS'][k]=float(level.get(k,0.))
                for k in sound['LEVELS_EXT']:
                    sound['LEVELS_EXT'][k]=float(original.get('LEVELS_EXT',{}).get(k,0.))
            ini(s.DOC/'cfg/audio.ini',sound)
            shutil.copyfile(s.DOC/'cfg/audio.ini',cr/'test_audio.ini')
        s.launch()
        lab=s.Lab();a=lab.a
        limit=time.monotonic()+65
        while not (a[0]==2741 and a[4]>0 and a[2]==0 and a[1]>120 and a[3]==0):
            if time.monotonic()>limit or s.read()['pid'] not in s.sessions():raise RuntimeError(('AC failed to start',a[:11].copy()))
            time.sleep(.12)
        assert lab.p[0]==0
        print('Running',src.name,'frames',a[1],flush=True)
        yield lab
    finally:
        try:
            if lab is not None and lab.a[0]==2741:
                lab.a[31:36]=0;lab.a[30]=0;lab.a[10]=5
                end=time.monotonic()+6.
                while time.monotonic()<end and s.read()['pid'] in s.sessions():time.sleep(.15)
            # Own AC child only. Normal route above uses the simulator's EXIT command.
            if s.read()['pid'] in s.sessions():
                import psutil
                p=psutil.Process(s.read()['pid'])
                assert Path(p.exe()).resolve()==(s.GAME/'acs.exe').resolve()
                assert abs(p.create_time()-s.read()['at'])<6
                p.terminate();p.wait(9)
            assert not s.sessions()
        finally:
            assert not s.sessions()
            for log in ('log.txt','custom_shaders_patch.log','errors.txt'):
                p=s.DOC/'logs'/log
                if p.is_file():shutil.copyfile(p,cr/log)
            if s.APP.is_dir():
                guard(s.APP,s.GAME/'apps/lua')
                s.APP.rename(safe/'rig')
            if swapped and liveaudio.exists():
                guard(liveaudio,s.GAME/'apps/lua')
                liveaudio.rename(safe/'audio-tested')
            if (safe/'saved-audio').is_dir():
                (safe/'saved-audio').rename(liveaudio)
            if (safe/'original').is_dir():
                if s.DEST.exists():s.DEST.rename(safe/'tested')
                (safe/'original').rename(s.DEST)
            rec=s.read()
            prov=s.DEST/'data/proview_nodes.ini'
            if prov.is_file() and 'data/proview_nodes.ini' not in rec['car_before'] and prov.stat().st_mtime>=rec.get('at',time.time())-1:
                prov.rename(safe/'test-proview_nodes.ini')
            s.restore()
            assert files(s.DEST)==rec['car_before']
            print('Verified original game files and settings',flush=True)


def view(a,mode):
    if isinstance(mode,(list,tuple)):
        a[14:21]=mode;a[10]=7
    elif mode is not None:
        a[11]=max(0,mode);a[10]=3 if mode<0 else 8
    time.sleep(.42)


def snap(a,cr,idx,name,mode=None):
    view(a,mode)
    q=s.APP/f'frame_{idx}.png'
    assert not q.exists() and idx<500
    a[12]=idx;a[13]=0;a[10]=6
    deadline=time.monotonic()+14
    while not (q.exists() and q.stat().st_size and a[13]==1):
        if time.monotonic()>deadline or a[13]<0:raise RuntimeError(('capture',idx,a[13]))
        time.sleep(.04)
    shutil.copyfile(q,cr/(name+'.png'))
    with Image.open(q) as im:
        im.thumbnail((1040,650))
        im.convert('RGB').save(cr/(name+'_sm.jpg'),quality=94)
    print('frame',name,flush=True)


def timings(lab,cr,title,start,end,wall):
    assert 10<end-start<24000,(start,end)
    frames=lab.p[900000:1044000].reshape(-1,6)
    data=frames[np.arange(start+1,end+1)%24000].astype('f8')
    assert np.allclose(data[:,0],np.arange(start+1,end+1))
    assert np.isfinite(data).all() and np.all(data[:,1]>=0)
    np.savetxt(cr/f'{title}.csv',data,fmt='%.8g',delimiter=',',header='frame,dt_s,csp_fps,onboard,speed_kmh,rpm',comments='')
    dt=data[:,1]*1000
    row=dict(n=len(dt),wall=wall,fps_wall=len(dt)/wall,fps_csp=float(np.median(data[:,2])),
             dt_mean=float(dt.mean()),p50=float(np.median(dt)),p95=float(np.quantile(dt,.95)),p99=float(np.quantile(dt,.99)),
             p999=float(np.quantile(dt,.999)),over_11_11=int(np.sum(dt>1000/90)),onboard=float(data[:,3].mean()))
    print(title,{k:round(v,3) for k,v in row.items()},flush=True)
    return row

def profile(lab,cr,name,seconds):
    views=[('cockpit',-1),('threequarter',[2.55,3.43,1.14,0,.28,.15,31])]
    out={}
    if '--driver-only' in sys.argv:views=views[:1]
    for title,mode in views:
        a=lab.a
        view(a,mode);time.sleep(1.20)
        if title=='cockpit' and '--budget' in sys.argv:process_memory(cr)
        dump(cr/(title+'_gpu.json'),gpu())
        time.sleep(.80)
        t=time.perf_counter();start=int(a[1]);time.sleep(seconds)
        end=int(a[1]);wall=time.perf_counter()-t
        row=timings(lab,cr,title,start,end,wall)
        out[title]=row
    dump(cr/'timings.json',out)


def photos(lab,cr,drive):
    a=lab.a
    shots=[
       ('cockpit',-1),('front',[2.68,3.39,1.25,0,.30,.15,30]),
       ('side',[4.34,.37,.62,0,.27,.26,31]),
       ('beauty',[2.65,3.96,1.10,0,.31,.10,29]),
       ('low',[3.03,3.66,.55,0,.31,.12,29]),
       ('hoop',[.0,-.16,1.08,0,1.91,.11,61]),
       ('turn',[2.7,2.79,.89,.0,.45,.25,35]),
       ('cover',[3.35,3.52,1.12,0,.49,.24,28.75]),
       ('fullside',[4.18,.08,.52,0,.33,.27,30]),
       ('rear',[-2.80,-2.99,1.11,0,.20,.19,30]),
       ('nose',[.0,4.30,.78,0,.22,.11,26]),
       ('details',[1.05,1.02,.86,0,.25,.36,53]),
       ('overhead',[.0,.40,5.35,0,.30,.0,42]),
       ('chase',0),('dash',4),
       ('outside',[2.54,3.55,.80,0,.33,.17,28]),
       ('b_lod',[14,16,5.,0,.25,.15,6.3]),
       ('c_lod',[40,47,14,0,.25,.15,2.25])]
    for num,(name,mode) in enumerate(shots,1):snap(a,cr,num,name,mode)
    if not drive:return
    view(a,-1)
    a[31:36]=0;a[30]=1
    time.sleep(.4);assert a[37]==1
    a[34]=1;time.sleep(.37)
    assert a[42]==1,a[42]
    start=time.monotonic();samples=[]
    for j in range(28):
        a[31]=min(.53,.53*(j+1)/11)
        time.sleep(.089)
        samples.append(a[40:63].copy().tolist())
    print('Under power',a[[40,41,42,43,45,49,50,52]].round(3),flush=True)
    a[31]=.07
    snap(a,cr,50,'running')
    a[33]=.20
    snap(a,cr,51,'steering')
    samples.append(a[40:63].copy().tolist())
    a[33]=0;a[31]=0;a[32]=.26
    time.sleep(.48);samples.append(a[40:63].copy().tolist())
    deadline=time.monotonic()+8
    while a[40]>.2 and time.monotonic()<deadline:time.sleep(.07)
    samples.append(a[40:63].copy().tolist())
    dump(cr/'drive.json',samples)
    print('Stopped',a[40],flush=True)
    assert max(x[0] for x in samples)>30 and max(x[1] for x in samples)>1100 and a[40]<.5
    a[30]=0


def sweep(lab,cr):
    """Use the ordinary AC driver controls for a straight pull and lift. Lab only."""
    assert os.getenv('BB_TRACK',PAD)==PAD
    a=lab.a
    view(a,-1)
    a[31:36]=0;a[30]=1
    time.sleep(.3);assert a[37]==1
    a[34]=1;time.sleep(.31)
    assert a[42]==1,a[42]
    if '--motion' in sys.argv:
        time.sleep(1.15)
        dump(cr/'sweep_gpu.json',gpu())
        time.sleep(.85)
    started=time.monotonic();samples=[];startframe=int(a[1])
    finish=None
    while True:
        t=time.monotonic()-started
        speed=float(a[40]);rpm=float(a[41])
        if finish is None and (speed>=139 or t>8.):finish=t
        elapsed=0. if finish is None else t-finish
        # Pilot holds part power at low speeds to avoid a traction-limited launch.
        if t<.48:gas=0
        elif t<1.16:gas=min(.59,(t-.48)*.90)
        elif speed<76:gas=.59
        else:gas=min(1.,.59+(speed-76)*.013)
        if finish is not None:gas=0
        a[31]=gas;a[32]=np.clip((elapsed-.72)*.64,0,.32)
        samples.append([t,a[5],rpm,a[43],a[44],speed,a[49],a[48],a[46],a[47],a[1]])
        if elapsed>1.3 and speed<.18 or t>20.:break
        time.sleep(.006)
    endframe=int(a[1])
    wall=time.monotonic()-started
    a[31:36]=0;a[30]=0
    if '--motion' in sys.argv:
        row=timings(lab,cr,'moving',startframe,endframe,wall)
        dump(cr/'timings.json',dict(moving=row))
    v=np.asarray(samples)
    np.savetxt(cr/'sweep.csv',v,fmt='%.8g',delimiter=',',
      header='wall_time_s,sim_ms,rpm,gas,brake,speed_kmh,motor_Nm,shaft_rpm,x,z,frame',comments='')
    print('Sweep, peak km/h, rpm, Nm, brake, stopped',v[:,[5,2,6,4]].max(0).round(3),round(float(a[40]),3),flush=True)
    assert v[:,2].max()>5300 and v[:,5].max()>118 and v[:,6].max()>115 and a[40]<.5
    assert np.any((v[:,2]>4100)&(v[:,3]<.02)&(v[:,4]<.01))
    assert np.any((v[:,2]>3200)&(v[:,4]>.18))
    assert (np.abs(v[:,7]-v[:,2])<120).mean()>.98


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Keep all session checks enabled. Do not use python -O.')
    if '--drive' in sys.argv:assert os.getenv('BB_TRACK',PAD)==PAD
    os.environ.setdefault('BB_WIDTH','1920');os.environ.setdefault('BB_HEIGHT','1080')
    src=ORIGINAL if sys.argv[1]=='base' else s.DEST if sys.argv[1]=='installed' else TMP/sys.argv[1]
    cr=TMP/'runs'/sys.argv[2];cr.mkdir(exist_ok=False,parents=True)
    apppath=s.GAME/'apps/lua'/APPNAME if sys.argv[1]=='installed' else app_for(src)
    dump(cr/'identity.json',dict(variant=sys.argv[1],car=files(src),track=os.getenv('BB_TRACK',PAD),
       audio=files(apppath) if apppath.is_dir() else {},profile='matched' if '--profile' in sys.argv else 'test'))
    with trial(src,cr) as lab:
        if '--listen' in sys.argv:
            print('Begin AC audio check',flush=True)
            time.sleep(float(os.getenv('OR_PREROLL','4')))
        if '--sweep' in sys.argv:
            assert '--drive' not in sys.argv
            sweep(lab,cr)
        if '--time' in sys.argv:profile(lab,cr,src.name,float(os.getenv('OR_SECONDS','9')))
        if '--photo' in sys.argv:photos(lab,cr,'--drive' in sys.argv)
        if '--single' in sys.argv:snap(lab.a,cr,1,'cockpit',-1)
    dump(cr/'complete.json',dict(restored=True,app_removed=not s.APP.exists(),gpu=gpu()))
    print('Complete',cr)
