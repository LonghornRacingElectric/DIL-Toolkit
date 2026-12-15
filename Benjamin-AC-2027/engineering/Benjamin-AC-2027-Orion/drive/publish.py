"""Make clean 60 fps film files from captured AC frames and their own sound."""
from timeline import *
import shutil

def encode_options(full):
    video=['-c:v','h264_nvenc','-preset','p6','-tune','hq','-profile:v','high',
        '-level:v','5.1' if full else '4.2','-rc','vbr','-cq','16' if full else '17',
        '-b:v','26M' if full else '14M','-maxrate:v','46M' if full else '24M',
        '-bufsize','70M' if full else '36M','-bf','3','-g','120','-spatial_aq','1',
        '-aq-strength','7','-rc-lookahead','24','-multipass','qres',
        '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
        '-color_range','tv','-pix_fmt','yuv420p','-tag:v','avc1']
    return video+['-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','-map_metadata','-1']

def video_chain(t,sec,n):
    first,last,add=t.bounds(sec,n)
    skip=''.join('+%d*gte(N\\,%d)'%(count,frame) for frame,count in add)
    chain=f'trim=start_frame={first}:end_frame={last},settb=expr=1/60,setpts=N{skip}'
    if add:chain+=',fps=60:start_time=0'
    return chain,first,last,add

def audio_file(p,pcm):
    assert len(pcm)>48000 and pcm.ndim==2 and pcm.shape[1]==2
    n=int(.16*SOUND)
    amp=np.sin(np.linspace(0,np.pi/2,n))[:,None]**2
    pcm[:n]*=amp
    pcm[-2*n:]*=np.cos(np.linspace(0,np.pi/2,2*n))[:,None]**2
    assert np.max(abs(pcm))<.977 and np.isfinite(pcm).all()
    wavfile.write(p,SOUND,pcm.astype('f4'))

def trimdata(t,sec,n):
    sample=t.q
    ix=sec+(t.start_marker-t.tick0)/RATE+np.arange(n)/RATE
    cols=['kmh','rpm','steer_deg','gas','brake','progress_m','wheels_out']
    v=np.column_stack([np.interp(ix,sample['t'],sample[c]) for c in cols])
    v[ix<0]=[0,1,0,0,0,sample['progress_m'][0],0]
    return v

def validate_video(file,n,full):
    with av.open(str(file)) as c:
        v=c.streams.video[0];a=c.streams.audio[0]
        assert (v.width,v.height)==((2560,1440) if full else (1920,1080))
        assert v.codec_context.name=='h264' and a.codec_context.name=='aac' and a.rate==SOUND
        assert v.average_rate==RATE and v.frames==n,(n,v.frames)
        assert abs(float(v.duration*v.time_base)-float(a.duration*a.time_base))<.025
        times=np.array([float(m.pts*m.time_base)for m in c.demux(v)if m.pts is not None])
        assert len(times)==n and np.allclose(np.sort(times),np.arange(n)/RATE,atol=.0001)
    volume=meters(file)
    assert -22<volume['lufs']<-12.5 and volume['peak']<=-.4,volume
    return dict(frames=n,rate=RATE,duration=round(n/RATE,4),output_audio=volume,bytes=file.stat().st_size,sha256=sha(file))

def full(t):
    if t.archived:raise ValueError('Publishing a new master requires the native capture')
    short={'cockpit':'cockpit','chase':'chase','follow':'chase','angles':'exterior'}[t.cam]
    sec,n=(-.75,54*RATE) if short=='exterior' else t.full()
    chain,start,stop,add=video_chain(t,sec,n)
    out=MEDIA/f'Benjamin-{short}.mp4'
    sound=t.r/'lap.wav'
    audio_file(sound,t.audio(sec,n))
    dest=t.r/(out.stem+'-mux.mp4')
    title='Benjamin 2027 | Magione | '+short.title()
    print('Encoding',short,n,flush=True)
    ffmpeg(['-y','-threads','8','-i',t.src,'-i',sound,'-map','0:v:0','-map','1:a:0',
         '-vf',chain,'-r','60',*encode_options(True),'-metadata','title='+title,
         '-metadata','artist=Longhorn Racing Electric','-metadata','comment=Offline AC practice with scripted driver inputs. Original in-game sound.',dest])
    result=validate_video(dest,n,True)
    shutil.copyfile(dest,out)
    assert sha(out)==result['sha256']
    data=trimdata(t,sec,n)
    np.savetxt(REPORTS/(short+'.csv'),np.column_stack([np.arange(n)/RATE,data]),fmt='%.6f',delimiter=',',comments='',
        header='video_s,kmh,rpm,steer_deg,throttle,brake,progress_m,wheels_out')
    stats=dict(t.stats,original_first_frame=start,original_stop_exclusive=stop,duplicate_intervals=add,
                published=result,source=t.name,drive=short,options=t.opts)
    save(REPORTS/(short+'.json'),stats)
    print(short,result,flush=True)
    return stats

if __name__=='__main__':
    for source in sys.argv[1:]:full(Take(source,False))
