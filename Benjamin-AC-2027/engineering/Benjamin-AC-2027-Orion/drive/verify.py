"""Check all delivered frames, audio, take synchronization and in-game evidence."""
from timeline import *
from PIL import Image

def check_video(name, rate, width, count, expected=None):
    p=MEDIA/f'Benjamin-{name}.mp4'
    actual=sha(p)
    if expected is not None:assert expected==actual
    with av.open(str(p)) as c:
        v=c.streams.video[0];a=c.streams.audio[0]
        assert v.average_rate==rate and (v.width,v.height)==(width,width*9//16)
        assert len(c.streams)==2 and v.codec_context.name=='h264'
        assert a.codec_context.name=='aac' and a.rate==48000 and a.channels==2
        assert v.frames==count and v.start_time==0 and a.start_time==0
        dt=float(v.duration*v.time_base-a.duration*a.time_base)
        assert abs(dt)<.025
        pts=sorted(float(m.pts*m.time_base) for m in c.demux(v) if m.pts is not None)
        assert len(pts)==count and np.allclose(pts,np.arange(count)/rate,atol=.0001,rtol=0)
    # Decode every frame. Use reduced-size luma for blank or held-frame checks.
    cmd=[FFMPEG,'-nostdin','-v','error','-xerror','-threads','8','-i',str(p),
         '-vf','scale=160:90:flags=fast_bilinear,format=gray','-an','-f','rawvideo','-pix_fmt','gray','pipe:1']
    run=subprocess.run(cmd,capture_output=True,timeout=300,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    assert run.returncode==0 and not run.stderr,run.stderr[-380:]
    frames=np.frombuffer(run.stdout,np.uint8).reshape(-1,160*90)
    assert len(frames)==count
    avg=frames.mean(axis=1)
    assert avg.min()>12 and avg.max()<245
    diff=np.concatenate([np.abs(np.diff(frames[i:i+121].astype(np.int16),axis=0)).mean(axis=1)
                         for i in range(0,len(frames)-1,120)])
    assert len(diff)==count-1
    # The car is stationary at the start. Look for holds after it has launched.
    hold=diff[2*rate:]<.05
    runlen=np.diff(np.flatnonzero(np.r_[True,~hold,True]))-1
    assert max(runlen)<.1*rate,(name,max(runlen))
    sound=meters(p)
    assert -22<sound['lufs']<-12.5 and sound['peak']<=-.4
    print(p.name,'frames',len(frames),'longest hold',int(max(runlen)),'audio',sound,flush=True)
    return dict(size_bytes=p.stat().st_size,sha256=actual,frame_count=count,width=width,
        height=width*9//16,fps=rate,seconds=round(count/rate,4),video_minus_audio_ms=round(dt*1000,3),
        min_mean_luma=round(float(avg.min()),3),peak_mean_luma=round(float(avg.max()),3),
        max_near_static_frames_after_2s=int(max(runlen)),audio=sound)

def log_check(t):
    csp=(t.r/'custom_shaders_patch.log').read_text(encoding='utf8',errors='replace')
    game=(t.r/'log.txt').read_text(encoding='utf8',errors='replace')
    assert 'R20 Hybrid 12 psi' in csp and 'Benjamin27 Orion running 7' in csp
    assert 'content/tracks/magione/' in game and 'content/cars/lhre_benjamin27_r20/data/' in game
    assert not (t.r/'errors.txt').stat().st_size
    restore=json.loads((t.r/'restored.json').read_text())
    assert restore['profile_restored'] and restore['car_and_audio_verified'] and restore['rig_removed']
    q=t.q
    # The control host reads t before computing its next command. The position
    # is copied after computation. Flag a row if AC updated during that interval.
    stamp=q['stamp']-1000*q['t']
    dt=stamp-np.median(stamp)
    good=np.abs(dt)<.05
    assert np.max(np.diff(q['t'][good]))<.025 and sum(~good)<len(q)*.001
    assert max(q['wheels_out'])==0 and np.all(np.diff(t.f['tick'])==1)
    meta=dict(rows=len(q),recording=t.name,peak_kmh=round(float(max(q['kmh'])),4),
        max_wheels_out=int(max(q['wheels_out'])),csp=re.search(r'CSP (v\S+ b\d+)',csp)[1],
        setup_verified=restore,noncontiguous_capture_ticks=int(np.sum(np.diff(t.f['tick'])!=1)),
        start_finish_s=t.crossings,clock_mismatches=[dict(control_time_s=round(float(q['t'][i]),6),
        stamp_offset_ms=round(float(dt[i]),4)) for i in np.where(~good)[0]],
        largest_gap_between_matched_rows_ms=round(float(max(np.diff(q['t'][good]))*1000),3),
        source_hashes={k:sha(t.r/k) for k in ('drive.csv','pictures.csv','options.json','audio.csv')})
    return meta,good

def correspondence(left,right,stop):
    times=np.arange(0,stop,1/60)
    def evaluate(item,checked):
        s,mask=item
        q=s.q[mask] if checked else s.q
        return np.array([np.interp(times,q['t'],q[c])for c in ('x','z')])
    def compare(checked):
        d=np.linalg.norm(evaluate(left,checked)-evaluate(right,checked),axis=0)
        return dict(p95_m=round(float(np.percentile(d,95)),5),
                    max_m=round(float(d.max()),5),max_at_s=round(float(times[d.argmax()]),4),
                    samples_over_3cm=int(sum(d>.03)))
    return dict(samples=len(times),end_s=round(float(times[-1]),4),all_rows=compare(False),
        matching_clocks_only=compare(True))

def verify():
    def data(name):return json.loads((REPORTS/(name+'.json')).read_text())
    c,h,e,b=[data(k) for k in ('cockpit','chase','edit','both')]
    assert not c['duplicate_intervals'] and not h['duplicate_intervals']
    sources=dict(cockpit=c['source'],chase=h['source'],angles=e['cuts'][0]['take'])
    takes={}
    checks={}
    for view,name in sources.items():
        t=Take(name,False)
        checks[view],mask=log_check(t)
        takes[view]=(t,mask)
    assert len(e['cuts'])>2
    for row in e['cuts']:
        assert sources[row['camera']]==row['take']
        assert row['finish_frame']-row['start_frame']==row['source_out_exclusive']-row['source_in']
    n=c['published']['frames']
    assert n==h['published']['frames']
    ne=e['output']['frames']
    x=data('exterior')
    assert x['source']==sources['angles'] and not x['duplicate_intervals']
    compare=dict(chase=correspondence(takes['cockpit'],takes['chase'],n/60-.75),
                 angles=correspondence(takes['cockpit'],takes['angles'],ne/60-.7))
    print('Position checks in metres',compare,flush=True)
    photos={}
    for label in ('front','cockpit','chase','turn','detail','overhead'):
        p=MEDIA/f'Benjamin-{label}.jpg'
        with Image.open(p) as im:
            im.load()
            assert im.size==(2560,1440)
        photos[p.name]=sha(p)
    film={}
    for name,rate,width,frames,digest in [
        ('preview',30,1280,ne//2,None),('Magione',60,1920,ne,e['output']['sha256']),
        ('both',60,1920,n,b['output']['sha256']),('cockpit',60,2560,n,c['published']['sha256']),
        ('chase',60,2560,n,h['published']['sha256']),
        ('exterior',60,2560,x['published']['frames'],x['published']['sha256'])]:
        film[name]=check_video(name,rate,width,frames,digest)
    save(REPORTS/'verification.json',dict(track='magione',model='lhre_benjamin27_r20',
         sources=checks,images=photos,files=film,alignment=compare,
         method=('Separate AC practices, matching control times sampled at 60 Hz. Raw and clock-matched XZ positions '
                 'are both reported. A matched row requires the vehicle timestamp and control clock to agree within '
                 '0.05 ms of their median difference. Frame selection and audio do not use these exclusions. '
                 'Image checks decode every frame, with 160 by 90 luma comparison after two seconds.')))
if __name__=='__main__':verify()
