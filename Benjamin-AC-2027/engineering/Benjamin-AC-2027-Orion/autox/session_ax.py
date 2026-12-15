"""Offline movie session with the installed Michigan 2018 autocross and Benjamin."""
from survey import *
import time,contextlib,sys,json
sys.path[:0]=[str(PROJ/'drive'),str(PROJ)]
os.environ['BH_SHOTS']=str(TEMP)
from session_drive import b,s,plan,ini_read,ini,put,dump,install
os.environ['BB_TRACK']=s.PAD
def ready():
    assert not s.sessions() and not s.SESSION.exists() and not s.APP.exists()
    assert install.status(s.GAME,install.manifest(install.OUT))=='release'
    return source()
@contextlib.contextmanager
def practice(r, sound=False, sun=-32, fps=180., spawn='START'):
    assert __debug__ and spawn in ('PIT','START','HOTLAP_START')
    track=ready()
    before=b.files(track.parent)
    origapp=b.app
    origlaunch=s.launch
    def app():
        origapp()
        file=s.APP/s.APP_LUA.name
        code=file.read_text(encoding='utf8')
        add=(PROJ/'drive/dashcam.lua').read_text(encoding='utf8')
        add=add.replace('  if q[100]~=677 then loadRoute() end','')
        add=add[:add.index('local beauty=')]+(HERE/'views.lua').read_text(encoding='utf8')+'\n'+add[add.index('local function extraAngle()'):]
        insert=(HERE/'exit_camera.lua').read_text(encoding='utf8')
        add=b.replace(add,'local function film(dt)',insert+'\nlocal function film(dt)')
        add=b.replace(add,'  dolly(dt,c)','  if q[210]==3 or q[210]==4 then exitCamera(dt,c) else dolly(dt,c) end')
        add+='\n'+(HERE/'observe.lua').read_text(encoding='utf8')+'\n'
        code=b.replace(code,"ac.getTrackID()=='magione'","ac.getTrackID()=='"+TRACK+"'")
        code=b.replace(code,'function script.update(dt)',add+'function script.update(dt)')
        code=b.replace(code,'  userInput()\n  cameraStep()', '  userInput()\n  cameraStep()\n  film(dt)\n  observe()')
        put(file,code)
    def launch():
        cfg=s.DOC/'cfg'
        state=s.read()
        assert state['driver'] and state['clean']
        race=ini_read(cfg/'race.ini')
        assert race['REMOTE']['ACTIVE']=='0' and race['RACE']['TRACK']==s.PAD
        assert race['RACE']['MODEL']=='lhre_benjamin27_r20' and race['RACE']['CARS']=='1'
        race['RACE']['TRACK']=TRACK
        race['SESSION_0']['SPAWN_SET']=spawn
        race['LIGHTING']['SUN_ANGLE']=sun
        ini(cfg/'race.ini',race)
        v=ini_read(cfg/'video.ini')
        v['VIDEO']['FPS_CAP_MS']=1000/fps
        v['POST_PROCESS'].update(DOF=0,GLARE=2)
        v['EFFECTS']['MOTION_BLUR']=0
        v['ASSETTOCORSA']['HIDE_ARMS']=0
        ini(cfg/'video.ini',v)
        assert ini_read(cfg/'race.ini')['RACE']['TRACK']==TRACK and track.is_file()
        assert ini_read(cfg/'controls.ini')['STEER']['FF_GAIN']=='0'
        dump(r/'settings.json',dict(track=TRACK,sha256=DIGEST,spawn=spawn,profile=Path(state['backup']).name,car='lhre_benjamin27_r20',
            fps=fps,sun=sun,sound=sound,video=v['VIDEO'],assists=ini_read(cfg/'assists.ini')['ASSISTS']))
        origlaunch()
    opts=['--profile']+(['--listen','--mix'] if sound else [])
    assert not any(x in sys.argv for x in ('--listen','--profile','--mix','--road'))
    sys.argv.extend(opts)
    b.app=app;s.launch=launch
    try:
        with b.trial(s.DEST,r) as lab:
            assert s.read()['car_before']==install.in_mod(install.manifest(install.OUT),install.CAR)
            assert lab.p[600]>0
            yield lab
    finally:
        del sys.argv[-len(opts):]
        b.app=origapp;s.launch=origlaunch
    ready()
    after=b.files(track.parent)
    assert all(after.get(k)==v for k,v in before.items())
    dump(r/'restored.json',dict(car_and_audio_verified=True,rig_removed=True,profile_restored=True,
         installed_track_bytes_verified=True,added_by_game=sorted(set(after)-set(before))))

def sample(p):
    c=int(p[600]);k=100000+(c%4096)*64
    row=p[k:k+64].copy().astype(float)
    assert row[0]==c
    return row

if __name__=='__main__':
    r=plan(sys.argv[1])
    with practice(r,spawn=sys.argv[2] if len(sys.argv)>2 else 'START') as lab:
        a,p=lab.a,lab.p
        print('initial',np.round(sample(p),4),flush=True)
        b.view(a,-1);b.snap(a,r,1,'cockpit')
        b.snap(a,r,2,'above',[0,-8.5,9.,0,5.,.1,51.])
        a[30]=1;a[34]=1;time.sleep(.45)
        print('in gear',np.round(sample(p)[:27],4),flush=True)
        a[31]=.25;time.sleep(1.6);a[31]=0
        print('moving',np.round(sample(p),4),flush=True)
        a[32]=.24;time.sleep(1.3);a[30]=0
