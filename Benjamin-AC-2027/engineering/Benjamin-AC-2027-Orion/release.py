"""Assemble and independently verify a deterministic AC mod zip. No game installation."""
from stage import *
from cad import Path
from common import dump
from PIL import Image
import re,zipfile,wave

OUT=HERE/'out'
REPORTS=HERE/'reports'
CAR_REL='content/cars/'+ID
TRACK_REL='content/tracks/'+PAD
APP_REL='apps/lua/'+APPNAME
TITLE='Benjamin-2027-R20-AC-Orion-assets.zip'


def verify_base():
    original=BASE/'out/Benjamin-2027-R20-AC.zip'
    assert sha(original)==ORIGINAL_SHA
    with zipfile.ZipFile(original) as z:
        source={'content/'+k:h for k,h in files(SOURCE).items()}
        assert len(z.namelist())==len(source)==57
        assert set(z.namelist())==set(source)
        for k,digest in source.items():
            assert hashlib.sha256(z.read(k)).hexdigest()==digest,k
    return source


def audit(folder):
    car=folder/CAR_REL
    app=folder/APP_REL
    assert files(folder/TRACK_REL)==files(SOURCE/'tracks'/PAD)
    assert len(files(car))==53 and len(files(app))==2
    body=verify_physics(car)
    assert set(body['graphic_changes'])=={'DRIVEREYES','BONNET_CAMERA_POS'}
    assert all(k in body['identical'] for k in [
        'data/tyres.ini','data/script.lua','data/aero.ini','data/suspensions.ini','data/engine.ini',
        'data/drivetrain.ini','data/brakes.ini','data/colliders.ini','collider.kn5','data/setup.ini',
        'data/r20_x.lut','data/r20_y.lut','data/r20_temp.lut','data/r20_wear.lut'])
    assert sha(app/(APPNAME+'.lua'))==sha(HERE/'orion_audio.lua')
    assert (app/'manifest.ini').is_file()
    assert 'ac.AudioEvent' not in (car/'extension/dashboard.lua').read_text(encoding='utf8')
    src=(app/(APPNAME+'.lua')).read_text(encoding='utf8')
    assert 'B27SOUND' not in src
    assert set(re.findall(r'ac\.(\w+)',src))<={'getCarID','getCar','getCarPhysics','getFolder','getSim','AudioEvent','AudioChannel','INIConfig','FolderID','log'}
    assert "if ac.getCarID(0)~='"+ID+"' then return end" in src
    audio=json.loads((TMP/'sample_report.json').read_text())
    assert set(p.name for p in (car/'extension').glob('*.wav'))=={v['name'] for v in audio['samples'].values()}
    for sample in audio['samples'].values():
        wav=car/'extension'/sample['name']
        assert sha(wav)==sample['sha256']
        with wave.open(str(wav),'rb') as f:
            assert (f.getnchannels(),f.getframerate(),f.getsampwidth())==(1,48000,2)
            assert abs(f.getnframes()/48000-sample['length_s'])<1.e-6
    visual={}
    for fld,size in [('preview.jpg',(1600,900)),('livery.png',(128,128))]:
        im=car/'skins/27_ember'/fld
        assert sha(im)==sha(HERE/'media'/fld)
        with Image.open(im) as pic:
            assert pic.size==size
            pic.verify()
    lod=ini_read(car/'data/lods.ini')
    last=0
    for j in range(3):
        key='LOD_'+str(j)
        item=lod[key]
        assert float(item['IN'])==last
        last=float(item['OUT'])
        x=check(car/item['FILE'])
        assert x['geometry']['all']['triangles']<[60000,30000,8500][j]
        assert x['geometry']['all']['meshes']<41
        assert all(k+'_'+c in x['nodes'] for k in ['WHEEL','SUSP'] for c in ['LF','RF','LR','RR'])
        assert all('STEER_'+s in x['nodes'] for s in ('HR','LR'))
        tire=x['shaders']['sidewall']
        assert tire['shader']=='ksTyres'
        assert list(tire['resources'])==['txDiffuse','txNormal','txDirty','txBlur','txNormalBlur']
        assert set(k for k,v in x['meshes'].items() if v['material']=='sidewall')=={
            'WHEEL_'+c+'_sidewall' for c in ('LF','RF','LR','RR')}
        assert tire['resources']['txBlur']!=tire['resources']['txDiffuse']
        if j<2:
            assert all('BENJAMIN_DISPLAY_'+s in x['meshes'] for s in ('HR','LR'))
            assert all('B27_MIRROR_'+s in x['meshes'] for s in ('L','R'))
        visual[key]=x
    assert last==2500
    visual['baseline']=check(ORIGINAL/(ID+'.kn5'))
    return body,visual,audio


def build(stage_dir,output=OUT):
    assert not output.exists(),output
    verify_base()
    assert stage_dir.is_dir() and app_for(stage_dir).is_dir()
    output.mkdir(parents=True)
    folder=output/'assettocorsa'
    shutil.copytree(stage_dir,folder/CAR_REL)
    shutil.copytree(app_for(stage_dir),folder/APP_REL)
    shutil.copytree(SOURCE/'tracks'/PAD,folder/TRACK_REL)
    physics,geometry,samples=audit(folder)
    manifest=files(folder)
    assert len(manifest)==64
    archive=output/TITLE
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for k in manifest:
            file=zipfile.ZipInfo(k,date_time=(2026,12,15,12,0,0))
            file.compress_type=zipfile.ZIP_DEFLATED
            file.external_attr=0o100644<<16;file.create_system=3
            z.writestr(file,(folder/k).read_bytes(),compresslevel=8)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and z.namelist()==list(manifest)
        assert all(hashlib.sha256(z.read(k)).hexdigest()==digest for k,digest in manifest.items())
    report=dict(zip=TITLE,zip_bytes=archive.stat().st_size,zip_sha256=sha(archive),files=manifest,
                previous_zip_sha256=ORIGINAL_SHA,previous_car=files(ORIGINAL),
                car_path=CAR_REL,track_path=TRACK_REL,app_path=APP_REL)
    dump(output/'manifest.json',report)
    put(output/'SHA256SUMS.txt',report['zip_sha256']+'  '+TITLE+'\n'+
        '\n'.join(h+'  assettocorsa/'+k for k,h in manifest.items()))
    if output==OUT:
        REPORTS.mkdir(exist_ok=True)
        for name,d in [('physics',physics),('kn5',geometry),('sample_sources',samples)]:
            dump(REPORTS/(name+'.json'),d)
        shutil.copy2(TMP/'monitor.json',REPORTS/'offline_monitor.json')
    print(TITLE,report['zip_bytes'],report['zip_sha256'])
    return report


if __name__=='__main__':
    if sys.argv[1]=='--check':
        verify_base()
        audit(OUT/'assettocorsa')
        m=json.loads((OUT/'manifest.json').read_text())
        assert sha(OUT/TITLE)==m['zip_sha256'] and files(OUT/'assettocorsa')==m['files']
        print('Verified archive, manifests, geometry, sound and original control files.')
    else:build(TMP/sys.argv[1])
