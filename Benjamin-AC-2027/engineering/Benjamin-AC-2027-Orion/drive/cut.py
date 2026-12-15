"""Frame-accurate cuts between three AC runs using their time from launch."""
from publish import *
import csv,time

# Integer 60 Hz frame positions, relative to the same pedal command.
# No changes to driving speed. Preserve uninterrupted acceleration and cornering.
PLAN=[
    (-42,'angles'),
    (206,'cockpit'),
    (530,'chase'),
    (810,'angles'),
    (1010,'cockpit'),
    (1220,'angles'),
    (1482,'chase'),
    (1686,'cockpit'),
    (1916,'chase'),
    (2110,'angles'),
    (2358,'cockpit'),
    (2598,'angles'),
    (2810,'chase'),
    (3020,None)
]

def take_frames(t,first,count):
    first-=t.source_offset
    assert first>=0
    with av.open(str(t.src)) as src:
        v=src.streams.video[0]
        if t.archived:assert first+count<=v.frames
        v.thread_type='AUTO';v.thread_count=8
        src.seek(int(max(first-3,0)/RATE/v.time_base),stream=v,backward=True)
        index=first
        for fr in src.decode(v):
            j=round(fr.time*RATE)
            if j<first:continue
            assert j==index and (fr.width,fr.height)==(2560,1440)
            yield fr
            index+=1
            if index==first+count:break
        assert index==first+count

def photo(t,sec,name=None):
    first=t.bounds(sec,1)[0]
    fr=next(take_frames(t,first,1))
    rgb=fr.reformat(format='rgb24',src_colorspace='ITU709',src_color_range=1,dst_color_range=2)
    dest=MEDIA/(name+'.jpg') if name else TEMP/('sample_'+t.name+'_'+str(round(sec*100))+'.jpg')
    rgb.to_image().save(dest,quality=96,subsampling=0,optimize=True)
    print('Still',name,first,dest.stat().st_size)

def compare(takes):
    t0,t1=PLAN[0][0],PLAN[-1][0]
    pos=np.arange(t0,t1)/RATE
    def values(t,col):return np.interp(pos,t.q['t'],t.q[col])
    base=takes['cockpit']
    result={}
    for key,t in takes.items():
        d=np.hypot(values(t,'x')-values(base,'x'),values(t,'z')-values(base,'z'))
        dv=np.abs(values(t,'kmh')-values(base,'kmh'))
        result[key]=dict(path_p95_m=round(float(np.percentile(d,95)),4),path_max_m=round(float(max(d)),4),
                         speed_p95_kmh=round(float(np.percentile(dv,95)),4),speed_max_kmh=round(float(max(dv)),4))
    return result

def edit(takes):
    t0,t1=PLAN[0][0],PLAN[-1][0];n=t1-t0
    # Crossfade sound alone over 120 ms at the cut using synchronized handles.
    amp=round(.060*SOUND)
    audio=np.zeros((n*PER,2),'f4')
    score=compare(takes)
    print('Comparison',score,flush=True)
    rows=[]
    telemetry=[]
    for i,(a,cam) in enumerate(PLAN[:-1]):
        b=PLAN[i+1][0]
        t=takes[cam]
        first,stop,add=t.bounds(a/RATE,b-a)
        assert not add,(cam,add)
        rows.append(dict(camera=cam,take=t.name,source_in=first,source_out_exclusive=stop,start_frame=a-t0,
                         finish_frame=b-t0,start_s=round((a-t0)/RATE,4),end_s=round((b-t0)/RATE,4)))
        extra=5
        src=t.audio((a-extra)/RATE,b-a+extra*2)
        win=src[extra*PER-amp:extra*PER+(b-a)*PER+amp]
        start=(a-t0)*PER;end=(b-t0)*PER
        f=np.linspace(0,np.pi/2,2*amp)[:,None]
        if i==0:win=win[amp:]
        else:
            win[:2*amp]*=np.sin(f)
            start-=amp
        if b==t1:win=win[:-amp]
        else:
            win[-2*amp:]*=np.cos(f)
            end+=amp
        audio[start:end]+=win
        telemetry.append(trimdata(t,a/RATE,b-a))
    peak=float(abs(audio).max())
    if peak>.86:audio*=.86/peak
    sound=TEMP/'edit.wav'
    audio_file(sound,audio)
    dest=TEMP/'Benjamin-Magione.mp4'
    cmd=[FFMPEG,'-hide_banner','-nostdin','-y','-loglevel','error','-f','rawvideo','-pix_fmt','yuv420p',
         '-s:v','2560x1440','-r','60','-i','pipe:0','-i',str(sound),'-map','0:v','-map','1:a',
         '-vf','scale=1920:1080:flags=lanczos:in_range=tv:out_range=tv',*encode_options(False),
         '-metadata','title=Benjamin 2027 | Magione | Cockpit and chase',
         '-metadata','artist=Longhorn Racing Electric','-metadata','comment=AC in-game footage. Matching solo runs with a scripted driver. Original game mix from each view.',str(dest)]
    with (TEMP/'edit.log').open('wb') as log:
        job=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for row in rows:
                print(row['camera'],row['start_s'],row['end_s'],flush=True)
                nframes=row['finish_frame']-row['start_frame']
                for fr in take_frames(takes[row['camera']],row['source_in'],nframes):
                    plane=fr.to_ndarray(format='yuv420p')
                    assert plane.flags.c_contiguous
                    job.stdin.write(plane.data)
        finally:
            job.stdin.close()
            result=job.wait(timeout=90)
            if result:raise RuntimeError((TEMP/'edit.log').read_text()[-1500:])
    metrics=validate_video(dest,n,False)
    print(metrics,flush=True)
    shutil.copyfile(dest,MEDIA/dest.name)
    assert sha(MEDIA/dest.name)==metrics['sha256']
    save(REPORTS/'edit.json',dict(cuts=rows,synchronization=score,output=metrics,
          audio='AC-only process loopback. Constant gain matching per source and 120 ms audio crossfades.'))
    np.savetxt(REPORTS/'edit.csv',np.column_stack([np.arange(n)/RATE,np.vstack(telemetry)]),
               fmt='%.6f',delimiter=',',comments='',header='video_s,kmh,rpm,steer_deg,throttle,brake,progress_m,wheels_out')
    return rows

def load_sources(names):
    return {k:Take(v,False) for k,v in zip(['cockpit','chase','angles'],names,strict=True)}

if __name__=='__main__':edit(load_sources(sys.argv[1:]))
