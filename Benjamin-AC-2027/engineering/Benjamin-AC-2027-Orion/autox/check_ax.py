"""Decode every delivered video and verify the inputs, game settings and clocks."""
from footage import *
from PIL import Image
from sweep import INPUTS
import csv, re

def get(path):
    return json.loads(path.read_text(encoding='utf8'))
def rep(k):return get(REPORTS/(k+'.json'))
def inspection(key):
    p=MEDIA/('Benjamin-'+key+'.mp4')
    info=rep('sweep-film' if key=='sweep' else key)
    x=info.get('video',info)
    frames=x['frames'];rate=x['rate']
    width=1280 if rate==30 else 2560 if key in ('cockpit','chase','exterior') else 1920
    assert x['sha256']==sha(p) and x['bytes']==p.stat().st_size
    with av.open(str(p)) as c:
        v=c.streams.video[0];a=c.streams.audio[0]
        assert len(c.streams)==2 and (v.width,v.height)==(width,width*9//16)
        assert v.average_rate==rate and v.codec_context.name=='h264' and v.frames==frames
        assert a.codec_context.name=='aac' and a.rate==48000 and a.channels==2
        assert v.start_time==0 and a.start_time==0
        dt=float(v.duration*v.time_base-a.duration*a.time_base)
        assert abs(dt)<.025
        pts=sorted(float(m.pts*m.time_base)for m in c.demux(v)if m.pts is not None)
        assert len(pts)==frames and np.allclose(pts,np.arange(frames)/rate,atol=.0001,rtol=0)
    cmd=[FFMPEG,'-nostdin','-v','error','-xerror','-threads','7','-i',str(p),
        '-vf','scale=160:90:flags=fast_bilinear,format=gray','-an','-f','rawvideo','-pix_fmt','gray','pipe:1']
    run=subprocess.run(cmd,capture_output=True,timeout=300,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    assert run.returncode==0 and not run.stderr,run.stderr[-400:]
    gray=np.frombuffer(run.stdout,np.uint8).reshape(-1,160*90)
    assert len(gray)==frames
    avg=gray.mean(axis=1)
    assert avg.min()>12 and avg.max()<245
    change=np.concatenate([np.abs(np.diff(gray[j:j+121].astype(np.int16),axis=0)).mean(axis=1)
                            for j in range(0,len(gray)-1,120)])
    assert len(change)==frames-1
    baseline=np.arange(frames)/rate
    active=baseline>=2.
    if key in ('exit','sweep','exit-preview'):
        cues=readcsv(REPORTS/(key.split('-')[0]+'-timeline.csv'))
        parts=cues['part'][::60//rate]
        assert len(parts)==frames and 2 in parts and 3 in parts
        active&=(parts==0)|(parts==3)
    still=(change<.05)&active[:-1]&active[1:]
    held=int(np.max(np.diff(np.flatnonzero(np.r_[True,~still,True]))-1))
    assert held<.1*rate,(key,held)
    audio=meters(p)
    assert -22<audio['lufs']<-12.5 and audio['peak']<=-.4
    print(p.name,'frames',frames,'max static in motion',held,'audio',audio,flush=True)
    return dict(width=width,height=width*9//16,frames=frames,rate=rate,duration_s=number(frames/rate),
        bytes=p.stat().st_size,sha256=x['sha256'],audio=audio,min_mean_luma=number(avg.min()),max_mean_luma=number(avg.max()),
        av_delta_ms=number(1000*dt),max_static_frames_real_time_after_2s=held)

def run_checks(k):
    folder=TEMP/k
    restored=get(folder/'restored.json')
    for key in ('profile_restored','car_and_audio_verified','installed_track_bytes_verified','rig_removed'):assert restored[key]
    assert not restored['added_by_game']
    cfg=get(folder/'settings.json')
    assert cfg['track']==TRACK and cfg['sha256']==DIGEST and cfg['car']=='lhre_benjamin27_r20'
    assert cfg['sound'] and cfg['video']['AASAMPLES']=='8'
    assert all(cfg['assists'][x]=='0' for x in ('STABILITY_CONTROL','ABS','TRACTION_CONTROL','IDEAL_LINE'))
    csp=(folder/'custom_shaders_patch.log').read_text(encoding='utf8',errors='replace')
    game=(folder/'log.txt').read_text(encoding='utf8',errors='replace')
    assert 'R20 Hybrid 12 psi' in csp and 'Benjamin27 Orion running 7' in csp
    assert 'content/tracks/'+TRACK+'/' in game and 'content/cars/lhre_benjamin27_r20/data/' in game
    assert not (folder/'errors.txt').stat().st_size
    q=readcsv(folder/'drive.csv')
    pics=readcsv(folder/'pictures.csv')
    u=get(folder/'run.json')
    assert np.all(np.diff(pics['tick'])==1)
    assert np.min(q['matching'])==1 and np.max(abs(q['paired']))==0 and np.max(abs(q['practice']))==0
    assert np.all(np.diff(q['t'])>0)
    assert np.ptp(q['sim_ms']-q['stamp'])<.05
    assert q['wheels_out'].max()==0 and np.max(q['collision'])==0
    if k in INPUTS:assert q['t'][-1]>6.30 and u['result']=='timeout'
    if k in ('cab07','beauty07','tail07b'):assert u['result']=='complete'
    return dict(restored=restored,session=u['result'],csp=re.search(r'CSP (v\S+ b\d+)',csp)[1],
        track=cfg['track'],r20_psi=12,assists=cfg['assists'],car=cfg['car'],controls=len(q),ticks=len(pics),
        all_saved_ticks_contiguous=True,first_saved_picture_id=int(pics['id'][0]),max_wheels_out=int(q['wheels_out'].max()),
        max_collision=number(q['collision'].max()),max_sample_gap_ms=number(np.diff(q['t']).max()*1000),
        clock_drift_ms=number(np.ptp(q['sim_ms']-q['stamp'])),hashes={p:sha(folder/p)for p in ['options.json','drive.csv','audio.csv','pictures.csv']})
def footage_validation():
    jobnames=['cab07','tail07b','beauty07','break01',*INPUTS]
    track=source()
    state={k:run_checks(k)for k in jobnames}
    report=rep('full-runs')
    assert max(z['max_position_m']for z in report['alignment'].values())<.04
    assert np.ptp([z['timed_s']for z in report['takes'].values()])<.002
    for name,z in report['takes'].items():
        assert z['min_cone_wide_m']>0 and z['flagged_objects']==0 and z['off']==0
        assert z['max_collision']==0 and not z['clocks']['dropped_at_s']
        vals=readcsv(REPORTS/(name+'.csv'))
        assert len(vals)==4766 and np.allclose(vals['video_s'],np.arange(4766)/60,atol=.000001,rtol=0)
        assert all(np.isfinite(vals[key]).all() for key in vals.dtype.names)
    assert rep('pickup')['max_measured_steering_difference_deg']<.6
    assert rep('sweep')['max_steering_span_deg']<.9
    assert rep('sweep')['entry_speed_span_kmh']<.01
    out={}
    for k in ['cockpit','chase','exterior','both','exit','sweep','limit','lap-preview','exit-preview','limit-preview']:
        out[k]=inspection(k)
    assert {p.name for p in MEDIA.glob('*.mp4')}=={'Benjamin-'+k+'.mp4'for k in out}
    pics={}
    for f in sorted(MEDIA.glob('*.jpg')):
        with Image.open(f)as ph:
            assert ph.size in [(1920,1080),(2560,1440)]
            pics[f.name]=dict(size=list(ph.size),sha256=sha(f))
            ph.verify()
    for k,spec in rep('stills').items():assert pics['Benjamin-'+k+'.jpg']['sha256']==spec['sha256']
    for k in ('cab07','tail07b','beauty07'):
        f=get(TEMP/k/'trim.json')
        assert sha(MEDIA/f['name'])==f['sha256']
    dump(REPORTS/'verification.json',dict(track=track.name,track_sha256=sha(track),
         checks='Decodes all frames, checks real-time sections for freezes after 2 s, checks packet times, audio and source hashes. Comparison pauses are intentional.',
         runs=state,alignment=report['alignment'],media=out,jpg=pics))
    print('Checks complete',sum(v['frames']for v in out.values()),'decoded frames',len(pics),'stills')
if __name__=='__main__':footage_validation()
