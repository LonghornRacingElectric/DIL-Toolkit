"""Stage a new car from the checked 2027 DIL. Limit writes to a fresh local directory."""
from cad import BASE,TMP,HERE
from geometry import EYE,ANGLE,STEER
from common import ID,PAD,sha,put,ini,fmt
from readback import check
import shutil,sys,math,hashlib,json,configparser

APPNAME='Benjamin27Audio'
SOURCE=BASE/'out/assettocorsa/content'
ORIGINAL=SOURCE/'cars'/ID
ORIGINAL_SHA='9ea43b3a986cca72c3b16612ef724122038214749e13d7adcaafad24c46629a7'
SCRIPT_SHA='1ba44b66144fdbb426b2ed122bdfa3d17cbffe338526e475aed68567fd3e772d'
def files(root):
    return {q.relative_to(root).as_posix():sha(q) for q in sorted(root.rglob('*')) if q.is_file()}

def ini_read(path):
    c=configparser.RawConfigParser(strict=False)
    c.optionxform=str;c.read(path,encoding='utf8')
    return {k:dict(c[k]) for k in c.sections()}


def verify_physics(target):
    ref=files(ORIGINAL)
    got=files(target)
    changes={p for p in set(ref)|set(got) if got.get(p)!=ref.get(p)}
    visual={ID+'.kn5',ID+'_lod_b.kn5',ID+'_lod_c.kn5','ui/ui_car.json','data/lods.ini',
            'data/car.ini','data/dash_cam.ini','data/cameras.ini','data/ambient_shadows.ini',
            'skins/27_ember/ui_skin.json','skins/27_ember/livery.png','skins/27_ember/preview.jpg',
            'extension/dashboard.lua','extension/ext_config.ini'}
    for p in changes:
        assert p in visual or (p.startswith('extension/') and p.endswith('.wav')),p
    a=ini_read(ORIGINAL/'data/car.ini');b=ini_read(target/'data/car.ini')
    g=a.pop('GRAPHICS');h=b.pop('GRAPHICS')
    assert a==b and g.keys()==h.keys()
    modified={k:(g[k],h[k]) for k in g if g[k]!=h[k]}
    assert set(modified)<=set(['DRIVEREYES','ON_BOARD_PITCH_ANGLE','BONNET_CAMERA_POS'])
    assert got['data/script.lua']==SCRIPT_SHA
    return dict(script=SCRIPT_SHA,changed=sorted(changes),graphic_changes=modified,
                identical=sorted(k for k in got if k not in changes))


def replace(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def controller(folder,with_sound):
    a=(ORIGINAL/'extension/dashboard.lua').read_text(encoding='utf8')
    a=replace(a,'vec3(.172*side,.585,-.217),pole=vec3(side*.32,-1,-.21)',
               'vec3(.178*side,.551,-.021895264),pole=vec3(side*.37,-1,-.20)')
    a=replace(a,'arm.side*.131)-tr.look*.011','arm.side*.104)-tr.look*.010')
    a=replace(a,'vec3(h.x,.534+.961262*h.y+.275637*h.z,.235-.275637*h.y+.961262*h.z)',
              'vec3(h.x,.509+.88417*h.y-.46715*h.z,.517104736+.46715*h.y+.88417*h.z)')
    a=a.replace('.253^2','.305^2').replace('.255^2','.306^2')
    if with_sound:
        a=a.replace('Original motor-order loops and instrumentation for the local R20 model.',
                    'Benjamin DIL. Orion samples mapped to the Benjamin shaft speed and torque.')
        a=a[:a.index('local path =')] + a[a.index('local white='):]
        a=replace(a,'  audio(dt)\n','')
    put(folder/'extension/dashboard.lua',a)


def app_for(dest):
    return dest.with_name(dest.name+'-app')


def make_app(dest):
    assert not dest.exists()
    dest.mkdir()
    ini(dest/'manifest.ini',{'ABOUT':dict(NAME='Benjamin 27 Audio',AUTHOR='LHRe',VERSION='1.0',
         DESCRIPTION='Orion onboard samples for the LHRe Benjamin 2027 DIL. Player only.'),
         'CORE':dict(LAZY='NONE',BACKGROUND='LUA')})
    shutil.copy2(HERE/'orion_audio.lua',dest/(APPNAME+'.lua'))


def stage(dest,*,with_sound=True,art=None):
    assert sha(BASE/'out/Benjamin-2027-R20-AC.zip')==ORIGINAL_SHA
    assert sha(ORIGINAL/'data/script.lua')==SCRIPT_SHA
    assert not dest.exists(),dest
    shutil.copytree(ORIGINAL,dest)
    data=dest/'data'
    art=art or TMP/'geometry'
    for file in sorted(art.glob('*.kn5')):
        assert file.name.startswith(ID)
        shutil.copy2(file,dest/file.name)
    a=(data/'car.ini').read_text()
    a=replace(a,'DRIVEREYES=0,0.765,-0.235','DRIVEREYES='+fmt(EYE))
    a=replace(a,'BONNET_CAMERA_POS=0,0.764,0.225','BONNET_CAMERA_POS=0,0.745,0.65')
    put(data/'car.ini',a)
    ini(data/'dash_cam.ini',{'DASH_CAM':dict(POS=[0,.804,.133],EXP=29,PITCH=-6)})
    ini(data/'lods.ini',{
      'COCKPIT_HR':dict(DISTANCE_SWITCH=6),
      'DRIVER_HR':dict(DISTANCE_SWITCH=20),
      'LOD_0':dict(FILE=ID+'.kn5',IN=0,OUT=18),
      'LOD_1':dict(FILE=ID+'_lod_b.kn5',IN=18,OUT=55),
      'LOD_2':dict(FILE=ID+'_lod_c.kn5',IN=55,OUT=2500)})
    ini(data/'ambient_shadows.ini',{'SETTINGS':dict(WIDTH=.72,LENGTH=1.52)})
    # Roll hoop, right front corner, nose, left side, rear, chase.
    cams=ini_read(data/'cameras.ini')
    for j,pos in enumerate([[0,1.166,-.18],[.45,.55,.97],[0,.56,1.65],[-.455,.51,.12],
                            [.0,.59,-1.135],[0,1.465,-1.88]]):
        cams[f'CAMERA_{j}']['POSITION']=fmt(pos)
    ini(data/'cameras.ini',cams)
    controller(dest,with_sound)
    if with_sound:
        wavs=sorted((TMP/'samples').glob('*.wav'))
        assert len(wavs)==7
        make_app(app_for(dest))
        for w in (dest/'extension').glob('*.wav'):
            if w.name not in {p.name for p in wavs}:
                assert (ORIGINAL/'extension'/w.name).is_file() and sha(w)==sha(ORIGINAL/'extension'/w.name)
                w.unlink()
        for w in wavs:shutil.copy2(w,dest/'extension'/w.name)
    ui=dest/'ui/ui_car.json'
    info=json.loads(ui.read_text())
    info['description']=replace(info['description'],'Original concept body and synthesized motor sound.',
             'The lightweight Orion shell and wings are visual only. Benjamin 27 Audio uses Orion onboard samples and follows Benjamin RPM and load. Install both the apps and content folders.')
    put(ui,json.dumps(info,indent=2))
    skin=dest/'skins/27_ember'
    ui=skin/'ui_skin.json';info=json.loads(ui.read_text())
    info['skinname']='27 | Benjamin • Carbon & burnt orange'
    put(ui,json.dumps(info,indent=2))
    for name in ['livery.png','preview.jpg']:
        if (HERE/'media'/name).is_file():shutil.copy2(HERE/'media'/name,skin/name)
    return verify_physics(dest)


if __name__=='__main__':
    print(stage(TMP/sys.argv[1],with_sound='--silent-art' not in sys.argv)['changed'])
