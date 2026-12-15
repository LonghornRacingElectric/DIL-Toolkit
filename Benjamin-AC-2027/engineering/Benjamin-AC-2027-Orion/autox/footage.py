"""Use each AC capture's game clock for footage, telemetry and process audio."""
from audit import *
import os,shutil,subprocess
sys.path.insert(0,str(PROJ/'drive'))
from timeline import FFMPEG,ffmpeg,sha,meters,readcsv,RATE,SOUND,PER,av
from publish import validate_video,encode_options,audio_file
import PIL.Image
def compact(x):return [number(a) for a in x]

class Clip(Pass):
    def __init__(self,name):
        super().__init__(name)
        r=self.r
        restore=json.loads((r/'restored.json').read_text())
        assert all(restore.get(k) for k in ('profile_restored','installed_track_bytes_verified','car_and_audio_verified','rig_removed'))
        self.src=r/'render.mkv'
        self.f=f=readcsv(r/'pictures.csv')
        self.a=a=readcsv(r/'audio.csv')
        assert np.allclose(self.q['sim_ms']-self.t*1000,self.q['sim_ms'][0],atol=.01)
        self.ts=(f['sim_ms']-self.q['sim_ms'][0])*.001
        self.offset=((self.q['qpc']-self.t).mean()-np.median(a['qpc_audio']-a['start_sample']/48000))
        self.tick0=np.median(f['tick']-self.ts*RATE)
        self.frame0=round(self.tick0)-int(f['tick'][0])
        self.time_err_ms=np.percentile(np.abs(self.ts-(f['tick']-self.tick0)/RATE)*1000,99)
        assert self.time_err_ms<10
        assert np.all(np.diff(f['tick'])>0)
        assert (r/'ac.pcm').stat().st_size/4==a['start_sample'][-1]+a['samples'][-1]
        assert np.allclose(np.diff(a['start_sample']),a['samples'][:-1])
        self.pcm=np.memmap(r/'ac.pcm',dtype='<i2',mode='r').reshape(-1,2)
        self.raw=meters(r/'ac.pcm',True)
        self.gain=min(-2.8-self.raw['peak'],-16.2-self.raw['lufs'])
        self.known=(r/'trim.json')
        self.origin=0
        if not self.src.is_file():
            old=json.loads(self.known.read_text())
            self.src=MEDIA/old['name']
            assert sha(self.src)==old['sha256']
            self.origin=old['raw_first']
        with av.open(str(self.src))as c:
            v=c.streams.video[0]
            assert (v.width,v.height,v.average_rate)==(2560,1440,60)
    def index(self,t):
        tick=int(round(self.tick0)+round(t*60))
        j=int(np.searchsorted(self.f['tick'],tick))
        assert j<len(self.f) and self.f['tick'][j]==tick,(self.name,t,j,tick)
        return j
    def portion(self,t,n):
        j=self.index(t)
        assert j+n<=len(self.f) and np.all(np.diff(self.f['tick'][j:j+n])==1)
        assert j>=self.origin
        return j-self.origin
    def frames(self,t,n,w=None,h=None):
        index=self.portion(t,n)
        with av.open(str(self.src)) as c:
            st=c.streams.video[0];st.thread_type='AUTO';st.thread_count=7
            c.seek(int(max(0,index-2)/60/st.time_base),stream=st,backward=True)
            for fr in c.decode(st):
                i=round(fr.time*60)
                if i<index:continue
                assert i==index
                if w:
                    fr=fr.reformat(width=w,height=h,format='rgb24',src_colorspace='ITU709',src_color_range=1,dst_color_range=2,
                                     interpolation='BICUBIC')
                yield fr
                index+=1;n-=1
                if n==0:break
            assert n==0
    def still(self,t,name,full=True):
        w,h=(2560,1440) if full else (848,477)
        fr=next(self.frames(t,1,w,h))
        dst=(MEDIA if full else TEMP)/(name+'.jpg')
        fr.to_image().save(dst,quality=96,subsampling=0,optimize=True)
        return self.f['sim_ms'][self.index(t)]
    def audio(self,t,n):
        k=round((self.offset+t+(round(self.tick0)-self.tick0)/60)*48000)
        assert k>=0 and k+n*PER<=len(self.pcm)
        return self.pcm[k:k+n*PER].astype(np.float32)*(10.**(self.gain/20)/32768.)
    def clocks(self):
        gap=np.diff(self.f['tick'])
        return dict(take=self.name,t0=self.frame0,nframes=len(self.f),frame_error_p99_ms=number(self.time_err_ms),
           dropped_at_s=compact(self.ts[:-1][gap>1]),sound_to_launch_s=number(self.offset),audio_gain_db=number(self.gain),
           qpc_abs_error_p99_ms=number(np.percentile(abs(self.q['qpc']-self.t-np.median(self.q['qpc']-self.t)),99)*1000),
           stamp_delta_ms=number(np.ptp(self.q['stamp']-self.q['sim_ms'])),rendered_span_s=compact(self.ts[[0,-1]]))

def video_args(high=True,mbps=24):
    v=encode_options(high)
    del v[v.index('-cq'):v.index('-cq')+2]
    for k,r in [('-b:v',1),('-maxrate:v',1.46),('-bufsize',2.15)]:v[v.index(k)+1]=str(round(mbps*r))+'M'
    return v

def place(dest,n,high):
    info=validate_video(dest,n,high)
    path=MEDIA/dest.name
    shutil.copyfile(dest,path)
    assert info['sha256']==sha(path)
    return info
def full(u,start,n,name,title):
    assert u.src.name=='render.mkv'
    first=u.portion(start,n);dest=TEMP/('Benjamin-'+name+'.mp4')
    audio_file(u.r/'aligned.wav',u.audio(start,n))
    vf='trim=start_frame=%d:end_frame=%d,settb=expr=1/60,setpts=N'%(first,first+n)
    ffmpeg(['-y','-threads',8,'-i',u.src,'-i',u.r/'aligned.wav','-map','0:v','-map','1:a',
        '-vf',vf,'-r',60,*video_args(True,25),'-metadata','title=Benjamin | Michigan AutoX | '+title,
        '-metadata','artist=Longhorn Racing Electric','-metadata','comment=Assetto Corsa practice with scripted driver and in-game sound. FSAE Michigan 2018 AutoX beta.',dest])
    info=place(dest,n,True)
    dump(u.known,dict(name=dest.name,sha256=info['sha256'],raw_first=first,start=start,frames=n))
    dump(REPORTS/(name+'.json'),dict(capture=u.clocks(),video=info,first=first,launch_s=-start))
    print(name,info,flush=True)
    return info
if __name__=='__main__':
    for name in sys.argv[1:]:print(Clip(name).clocks())
