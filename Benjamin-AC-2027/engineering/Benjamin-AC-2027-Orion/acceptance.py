"""Corroborate the installed solo AC drives, published package and earlier sound probe."""
import json,os,re,shutil,sys,zipfile
from pathlib import Path
import numpy as np
import install
from stage import HERE, TMP, ID, PAD, ini_read, verify_physics, files, sha
from probe import INSTRUMENT
from common import dump
from release import REPORTS, OUT

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def session(label,m):
    r=TMP/'runs'/label
    info=read(r/'identity.json')
    done=read(r/'complete.json')
    assert info['variant']=='installed' and info['track']==PAD and info['profile']=='matched'
    assert info['car']==install.in_mod(m,install.CAR)
    assert info['audio']==install.in_mod(m,install.APP)
    assert done['app_removed'] and done['restored']
    begin=(r/'identity.json').stat().st_mtime
    end=(r/'complete.json').stat().st_mtime
    saved=[read(p) for p in (TMP/'qa').glob('session-*/restored.json') if begin<=p.stat().st_mtime<=end]
    assert len(saved)==1
    saved=saved[0]
    assert saved['car_before']==info['car'] and begin<=saved['at']<=end
    assert Path(saved['source']).resolve()==(install.GAME/install.CAR).resolve()
    doc=Path(os.environ.get('BB_DOC',Path.home()/'Documents/Assetto Corsa'))
    for rel,digest in saved['saved'].items():
        f=doc/rel
        assert (sha(f) if f.is_file() else None)==digest,rel
    log=(r/'custom_shaders_patch.log').read_text(encoding='utf8',errors='replace')
    assert (r/'errors.txt').stat().st_size==0
    assert 'B27SOUND,' not in log and 'No tyre meshes found:' not in log
    assert 'lua error' not in log.lower() and 'lua script error' not in log.lower()
    samples=re.findall(r'Benjamin27 Orion sample (\w+) valid=true',log)
    assert sorted(samples)==['body','fan','lift','low','overrun','pull','top']
    assert 'Benjamin27 Orion running 7 rpm' in log
    assert 'shadow caster generated from last LOD, 7979 triangles' in log
    cfg=ini_read(r/'test_video.ini')
    assert cfg['CAMERA']['MODE']=='DEFAULT'
    assert [int(cfg['VIDEO'][key]) for key in ('WIDTH','HEIGHT','AASAMPLES')]==[2560,1440,8]
    return dict(run=label,matched_file_hashes=True,restored_profile_entries=len(saved['saved']),
                samples_valid_and_running=samples,tyre_mesh_warnings=0,temporary_rig_removed=True,
                last_lod_shadow_triangles=7979)

def sound_equivalence(m):
    r=TMP/'runs'/'sound07'
    info=read(r/'identity.json')
    src=TMP/info['variant']
    assert files(src)==info['car']
    target=install.in_mod(m,install.CAR)
    changed=sorted(k for k in set(info['car'])|set(target) if info['car'].get(k)!=target.get(k))
    assert set(changed)=={ID+'.kn5',ID+'_lod_b.kn5',ID+'_lod_c.kn5','ui/ui_car.json',
                          'skins/27_ember/livery.png','skins/27_ember/preview.jpg'}
    probe=src.with_name(src.name+'-app')
    app=install.GAME/install.APP
    assert sha(probe/'manifest.ini')==sha(app/'manifest.ini')
    fn='Benjamin27Audio.lua'
    logged=(probe/fn).read_text(encoding='utf8')
    assert logged.count(INSTRUMENT)==1
    plain=logged.replace(INSTRUMENT+'\n','').replace('local probeT, probePrev=0,0\n','')
    assert plain==(app/fn).read_text(encoding='utf8')
    assert (r/'custom_shaders_patch.log').read_text(encoding='utf8',errors='replace').count('B27SOUND,')>=1000
    rec=read(REPORTS/'ac_audio.json')
    assert rec['session']==r.name and rec['pitch']['pct_within_5']>95
    assert rec['preview']['sha256']==sha(HERE/'media/Benjamin-in-AC.wav')
    assert all(v['all_in_range'] and v['all_playing'] for v in rec['timeline'].values())
    return dict(recording_run=r.name,car_changes_since_recording=changed,matching_samples=7,
                matching_lua_after_removing_logging=True,matching_physics=True,
                pitch_check=rec['pitch'],preview_sha256=rec['preview']['sha256'])

def verify(first,second,reference):
    if not __debug__:raise RuntimeError('Run without Python -O')
    m=install.manifest(OUT)
    assert install.manifest(reference/'delivery')==m
    assert install.status(install.GAME,m)=='release'
    assert not (install.GAME/'apps/lua/BenjaminBench27').exists()
    assert not (TMP/'qa/running.json').exists()
    car=install.GAME/install.CAR
    physics=verify_physics(car)
    assert set(physics['graphic_changes'])=={'BONNET_CAMERA_POS','DRIVEREYES'}
    bench=read(REPORTS/'benchmark_builds.json')['native02']
    assert bench['kn5']==sha(car/(ID+'.kn5')) and bench['script']==physics['script']
    assert bench['app']==install.in_mod(m,install.APP)
    assert files(TMP/'native02')==install.in_mod(m,install.CAR)
    a=session(first,m)
    b=session(second,m)
    x=TMP/'runs'/first
    d=np.array(read(x/'drive.json'))
    assert np.isfinite(d).all() and d[:,0].max()>45 and d[:,1].max()>2000 and d[-1,0]<.5
    assert np.abs(d[:,5]).max()>10 and d[:,3].max()>.5 and d[:,4].max()>.20 and d[:,9].max()>95
    assert all((x/(p+'.png')).is_file() for p in ['front','cockpit','running','steering','b_lod','c_lod','rear'])
    a.update(peak_kmh=float(d[:,0].max()),peak_rpm=float(d[:,1].max()),stop_kmh=float(d[-1,0]),
             peak_steering_degrees=float(np.abs(d[:,5]).max()),peak_motor_Nm=float(d[:,9].max()))
    y=TMP/'runs'/second
    q=np.genfromtxt(y/'sweep.csv',names=True,delimiter=',')
    # The Windows host clock repeats 15–16 ms ticks. AC's own frame ID
    # and session clock disambiguate rows sampled inside the same host tick.
    assert all(np.isfinite(q[col]).all() for col in q.dtype.names)
    assert np.all(np.diff(q['wall_time_s'])>=0)
    assert np.all(np.diff(q['frame'])>0) and np.all(np.diff(q['sim_ms'])>0)
    sim_s=(q['sim_ms']-q['sim_ms'][0])/1000
    assert abs(sim_s[-1]-q['wall_time_s'][-1])<.020
    assert q['speed_kmh'][0]<.5 and q['speed_kmh'][-1]<.5
    assert q['rpm'].max()>6100 and q['speed_kmh'].max()>138 and q['gas'].max()>.99
    assert np.any((q['rpm']>4500)&(q['gas']<.015)&(q['brake']<.015))
    assert np.any((q['rpm']>3500)&(q['brake']>.25))
    assert (abs(q['shaft_rpm']-q['rpm'])<120).mean()>.98
    b.update(peak_kmh=float(q['speed_kmh'].max()),peak_rpm=float(q['rpm'].max()),peak_motor_Nm=float(q['motor_Nm'].max()),
             stop_kmh=float(q['speed_kmh'][-1]),peak_brake=float(q['brake'].max()),high_speed_coast=True,
             samples=len(q),duration_s=float(sim_s[-1]),telemetry_sha256=sha(y/'sweep.csv'),
             elapsed_time_source='sim_ms minus first sim_ms. Host wall_time_s contains repeated ticks.',
             end_x_m=float(q['x'][-1]),end_z_m=float(q['z'][-1]))
    # Do not mistake a zero steering command for a straight path.
    runs=sorted((TMP/'runs').glob('wheelmove-*'))
    assert len(runs)==4
    cross={}
    with zipfile.ZipFile(REPORTS/'zero_steer.zip','w',compression=zipfile.ZIP_DEFLATED) as archive:
        for r in runs+[y]:
            source=read(r/'identity.json')
            assert source['car']==(m['previous_car'] if source['variant']=='base' else install.in_mod(m,install.CAR))
            data=np.genfromtxt(r/'sweep.csv',names=True,delimiter=',')
            z=data['z']-data['z'][0]
            x=data['x']-data['x'][0]
            assert z[-1]>220 and np.all(np.diff(z[z>1])>=-.001)
            cross[r.name]=np.interp([75,150,220],z,x).tolist()
            archive.write(r/'sweep.csv',r.name+'.csv')
    b['x_m_at_z_75_150_220_m']=cross
    b['x_m_spread']=np.ptp(np.array(list(cross.values())),axis=0).tolist()
    shutil.copyfile(y/'sweep.csv',REPORTS/'installed_sweep.csv')
    report=dict(package_sha256=m['zip_sha256'],files_verified=len(m['files']),matched_clean_rebuild=True,
                matched_benchmark=True,restorable_baseline=any(install.scan(p/install.CAR)==m['previous_car']
                  for p in install.BACKUPS.glob('before-install-*') if (p/install.CAR).is_dir()),
                physics_script_sha256=physics['script'],car_ini_graphics_changes=physics['graphic_changes'],
                turn=a,straight=b,recorded_audio=sound_equivalence(m),
                limits='64-bit solo desktop practice. In-game master muted in both final sessions. Separate audible probe verified the same samples and mix. No headset, physical controls or measured Benjamin acoustics.')
    assert report['restorable_baseline']
    dump(REPORTS/'installed.json',report)
    print('Verified package, rebuild, backup, drives, settings and audio mapping.')
    print('Turn and straight',a['peak_kmh'],b['peak_kmh'],b['peak_rpm'],b['stop_kmh'])

if __name__=='__main__':verify(sys.argv[1],sys.argv[2],TMP/sys.argv[3])
