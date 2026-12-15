"""Film the installed Benjamin in an offline AC practice session on Magione.
All camera and controls code belongs to the temporary CSP test app.
"""
import os,sys,contextlib,subprocess,time,json,math,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
sys.path.insert(0,str(PROJECT))
if not __debug__:raise RuntimeError('Keep verification enabled')
os.environ['BB_TRACK']='magione'
for k,v in dict(BB_WIDTH='1920',BB_HEIGHT='1080',OR_MSAA='4').items():os.environ.setdefault(k,v)
import bench as b
import install
from common import dump,ini,put,sha
from stage import ini_read
from PIL import Image
s=b.s
TMP=Path(os.getenv('BH_SHOTS',b.TMP/'movie'))
TMP.mkdir(exist_ok=True,parents=True)

def plan(label):
    assert label and label.replace('_','').replace('-','').isalnum()
    r=TMP/label
    r.mkdir(exist_ok=False)
    return r

@contextlib.contextmanager
def practice(run, *, sound=False, spawn='START',sun=24, fps=0,camfov=0, stow=False):
    assert spawn in ('START','PIT')
    assert install.status(s.GAME,install.manifest(install.OUT))=='release'
    assert not s.sessions() and not s.SESSION.exists()
    assert not any(x in sys.argv for x in ('--listen','--profile','--mix'))
    app0=b.app
    launch0=s.launch
    def movieapp():
        app0()
        f=s.APP/s.APP_LUA.name
        code=f.read_text(encoding='utf8')
        for src,dst in [
            ('function script.update(dt)',(HERE/'dashcam.lua').read_text(encoding='utf8')+'\nfunction script.update(dt)'),
            ('  userInput()\n  cameraStep()', '  userInput()\n  cameraStep()\n  film(dt)')]:
            assert code.count(src)==1
            code=code.replace(src,dst)
        put(f,code)
    def launch():
        cfg=s.DOC/'cfg'
        q=ini_read(cfg/'race.ini')
        assert q['RACE']['TRACK']=='magione' and q['REMOTE']['ACTIVE']=='0'
        q['SESSION_0']['SPAWN_SET']=spawn
        q['LIGHTING']['SUN_ANGLE']=sun
        ini(cfg/'race.ini',q)
        v=ini_read(cfg/'video.ini')
        v['VIDEO']['FPS_CAP_MS']=1000/fps if fps else 0
        v['POST_PROCESS'].update(DOF=0,GLARE=2)
        v['EFFECTS']['MOTION_BLUR']=0
        v['ASSETTOCORSA']['HIDE_ARMS']=0
        ini(cfg/'video.ini',v)
        if camfov:
            c=ini_read(cfg/'camera_onboard.ini')
            c.setdefault('MODE',{})['FOV']=float(camfov)
            ini(cfg/'camera_onboard.ini',c)
        if not sound:assert ini_read(cfg/'audio.ini')['LEVELS']['MASTER']=='0'
        launch0()
    b.app=movieapp;s.launch=launch
    opts=['--profile']+(['--listen','--mix'] if sound else [])
    sys.argv.extend(opts)
    try:
        with b.trial(s.DEST,run) as lab:
            meta=s.read()
            assert meta['car_before']==install.in_mod(install.manifest(install.OUT),install.CAR)
            dump(run/'settings.json',dict(spawn=spawn,sun=sun,rate=fps,sound=sound,profile=Path(meta['backup']).name))
            yield lab
    finally:
        del sys.argv[-len(opts):]
        b.app=app0;s.launch=launch0
    assert not s.sessions() and not s.SESSION.exists() and not s.APP.exists()
    assert install.status(s.GAME,install.manifest(install.OUT))=='release'
    dump(run/'restored.json',dict(profile_restored=True,car_and_audio_verified=True,rig_removed=True))

def probe(r,lab):
    a,p=lab.a,lab.p
    print('Windows',s.visible(s.read()['pid'])[:3])
    print('Initial',a[:11],a[40:50],p[100:136],flush=True)
    if p[100]==677:
        n=int(p[102]);path=p[300000:300000+5*n].reshape(-1,5).copy()
        assert n>500
        np.save(r/'line.npy',path)
        print('Path',n,path[[0,1,-1]],'length',p[101])
    b.view(a,-1)
    b.snap(a,r,1,'pit')
    p[121]=1;time.sleep(.5)
    print('Texture',p[120:134],flush=True)
    if p[124]>0:
        p[120]=1;time.sleep(.5)
    p[121]=0
    if p[103]==0 and p[104]==0:
        a[30]=1;a[34]=1;time.sleep(.35)
        a[31]=.22
        time.sleep(1.3)
        a[31]=0;a[33]=.12
        print('Drive',a[40:48],p[105:119],flush=True)
        time.sleep(.5)
        print('Steer',a[40:48],p[105:119],flush=True)
        a[33]=0;a[32]=.23;time.sleep(1)
        a[30]=0

if __name__=='__main__':
    r=plan(sys.argv[1])
    with practice(r,spawn=os.getenv('BH_SPAWN','START'),fps=120) as lab:probe(r,lab)
