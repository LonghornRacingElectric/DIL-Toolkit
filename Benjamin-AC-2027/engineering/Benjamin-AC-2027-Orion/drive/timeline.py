"""Align AC frames, simulation time, driven telemetry and the AC-only audio clock."""
from pathlib import Path
import numpy as np
import hashlib,os,re,json,sys,subprocess
import imageio_ffmpeg
from scipy.io import wavfile
from scipy import signal
import av

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
TEMP=Path(os.getenv('BH_SHOTS',PROJECT.parent/'tmp/orion-ac-20261215/movie'))
MEDIA=PROJECT/'media'/'magione'
MEDIA.mkdir(parents=True,exist_ok=True)
REPORTS=PROJECT/'reports'/'magione'
REPORTS.mkdir(parents=True,exist_ok=True)
FFMPEG=imageio_ffmpeg.get_ffmpeg_exe()
RATE=60
SOUND=48000
PER=SOUND//RATE

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):
    p.write_text(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf8')
def ffmpeg(args,level='error',timeout=900):
    task=subprocess.run([str(FFMPEG),'-hide_banner','-nostdin','-loglevel',level,*map(str,args)],
        capture_output=True,timeout=timeout,text=True,errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if task.returncode:
        raise RuntimeError(task.stderr[-2000:])
    return task.stderr
def meters(p,raw=False):
    s=ffmpeg([*(['-f','s16le','-ar','48000','-ac','2'] if raw else []),'-i',p,'-vn',
        '-af','ebur128=peak=true:framelog=verbose','-f','null','-'],level='info')
    lufs=float(re.findall(r'\bI:\s+(-?[\d.]+) LUFS',s)[-1])
    peak=float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',s)[-1])
    assert -70<lufs<0 and -70<peak<1
    return dict(lufs=lufs,peak=peak)

def readcsv(p):return np.genfromtxt(p,names=True,delimiter=',')
class Take:
    def __init__(self,name,check=True):
        self.name=name
        r=self.r=TEMP/name
        assert json.loads((r/'restored.json').read_text())['car_and_audio_verified']
        self.opts=json.loads((r/'options.json').read_text())
        self.cam=self.opts['view']
        self.src=r/'render.mkv'
        self.source_offset=0
        self.archived=not self.src.is_file()
        if self.archived:
            # A delivered 1440p master also works for reviewing old takes after
            # removing the temporary untrimmed capture. Keep original frame IDs.
            key={'cockpit':'cockpit','follow':'chase','chase':'chase','angles':'exterior'}[self.cam]
            old=json.loads((REPORTS/(key+'.json')).read_text())
            self.src=MEDIA/('Benjamin-'+key+'.mp4')
            assert old['source']==self.name and not old['duplicate_intervals']
            assert sha(self.src)==old['published']['sha256']
            self.source_offset=old['original_first_frame']
        q=self.q=readcsv(r/'drive.csv')
        f=self.f=readcsv(r/'pictures.csv')
        a=self.a=readcsv(r/'audio.csv')
        assert np.all(np.diff(f['tick'])>0) and len(q)>200
        assert np.allclose(a['samples'][:-1],np.diff(a['start_sample']))
        assert (r/'ac.pcm').stat().st_size/4==a['start_sample'][-1]+a['samples'][-1]
        assert max(abs(q['wheels_out']))==0
        assert np.percentile(np.abs(q['lateral_m'][q['t']>3.]),99.9)<1.3
        if len(q)>3000 and self.opts['lap']:
            assert q['t'][-1]>85 and sum(np.diff(q['progress_m'])<-1500)>=2
        # The shared image was published after this frame. The test app
        # increments its counter by one immediately after each publication.
        m=(f['frame']>q['frame'][0]+8)&(f['frame']<q['frame'][-1]-8)
        startSim=np.median(f['sim_ms'][m]*.001-np.interp(f['frame'][m]+1,q['frame'],q['t']))
        self.qstart=np.median(q['qpc']-q['t'])
        picSim=f['sim_ms']*.001-startSim
        self.tick0=np.median(f['tick']-picSim*RATE)
        self.sec=(f['tick']-self.tick0)/RATE
        self.audio_start=np.median(a['qpc_audio']-a['start_sample']/float(SOUND))
        self.offset=self.qstart-self.audio_start
        self.audio_time_error=(a['qpc_audio']-a['start_sample']/SOUND)-self.audio_start
        self.host_error=q['qpc']-q['t']-self.qstart
        self.sample_error=picSim-self.sec
        assert abs(np.median(f['qpc_ready']-self.qstart-self.sec)-1/RATE)<.025
        assert np.percentile(np.abs(self.host_error),99)<.025
        self.pcm=np.memmap(r/'ac.pcm',dtype='<i2',mode='r').reshape(-1,2)
        self.power=meters(r/'ac.pcm',True)
        # One constant gain for the recording. No music, synthesis or pitch edits.
        self.gain_db=min(-2.4-self.power['peak'],-16.5-self.power['lufs'])
        with av.open(str(self.src)) as c:
            self.width,self.height=c.streams.video[0].width,c.streams.video[0].height
            assert (self.width,self.height)==(2560,1440)
            assert c.streams.video[0].average_rate==RATE
        self.start_marker=int(round(self.tick0))
        crossing=q['t'][1:][np.diff(q['progress_m'])<-1500]
        self.crossings=[float(v) for v in crossing]
        self.stats=dict(camera=self.cam,resolution=[self.width,self.height],native_samples=len(f),
             render_frames=int(q['frame'][-1]-q['frame'][0]),peak_kmh=float(q['kmh'].max()),
             max_rpm=float(q['rpm'].max()),max_wheels_out=int(q['wheels_out'].max()),
             duration=float(q['t'][-1]),crossing_times_s=self.crossings,
             frame_period_p01_p50_p99_ms=np.percentile(np.diff(f['sim_ms']),[1,50,99]).round(4).tolist(),
             raw_audio=self.power,gain_db=round(self.gain_db,3),
             qpc_spread_p99_ms=round(float(np.percentile(np.abs(self.host_error),99)*1000),4),
             audio_spread_max_ms=round(float(abs(self.audio_time_error).max()*1000),4),
             audio_zero_to_launch_s=round(float(self.offset),5),
             frame_placement_p99_ms=round(float(np.percentile(abs(self.sample_error),99)*1000),4),
             recorded_speed_median_error_kmh=float(np.median(abs(np.interp(self.sec[m],q['t'],q['kmh'])-f['kmh'][m]))))
        if len(crossing)==2:self.stats['start_finish_interval_s']=float(crossing[1]-crossing[0])
        if check:
            print(name,self.stats,flush=True)
    def bounds(self,t,duration):
        aim=round(t*RATE)+self.start_marker
        tick=self.f['tick'].astype('i8')
        start=int(np.argmin(abs(tick-aim)))
        stop=int(np.argmin(abs(tick-(aim+duration))))
        if tick[start]!=aim or tick[stop]!=aim+duration:
            raise ValueError((t,duration,self.sec[[0,-1]]))
        delta=np.diff(tick[start:stop+1])-1
        add=[(int(k)+1,int(delta[k])) for k in np.flatnonzero(delta)]
        if max(delta,default=0)>1 or sum(delta)>.002*duration:
            raise ValueError('Insufficient frame coverage '+str(add[:15]))
        return start,stop,add
    def audio(self,t,n):
        at=round((self.offset+t+(self.start_marker-self.tick0)/RATE)*SOUND)
        assert at>=0 and len(self.pcm)>=at+n*PER
        return self.pcm[at:at+n*PER].astype('f4')*(10.**(self.gain_db/20.)/32768.)
    def full(self):
        assert len(self.crossings)==2
        return -.75,round((self.crossings[-1]+1.62)*RATE)
    def pitch(self):
        # Benchmark a freely running scene against the expected AC motor order.
        # Use non-overlapping windows; no fitted time-shift or pitch correction.
        n=int(np.floor(self.q['t'][-1]*RATE))-2
        x=self.audio(0,n).mean(1)
        win=4096
        x=x[:len(x)//win*win].reshape(-1,win)
        shaft=np.interp((np.arange(len(x))+.5)*win/SOUND,self.q['t'],self.q['rpm'])
        f=shaft*13/60.
        mag=np.abs(np.fft.rfft(x*np.hanning(win),n=8192))
        hz=SOUND/8192
        j=np.rint(f/hz).astype(int)
        mask=(shaft>1400)
        idx=(j[:,None]+np.arange(-26,27)[None,:]).clip(0,mag.shape[1]-1)
        band=np.take_along_axis(mag,idx,axis=1)
        peaks=idx[np.arange(len(idx)),np.argmax(band,axis=1)]*hz
        diff=100*np.abs(peaks[mask]/f[mask]-1)
        return dict(windows=int(mask.sum()),median_abs_percent=round(float(np.median(diff)),2),
             within_5_pct=round(float(np.mean(diff<5.)*100),2))
if __name__=='__main__':
    for name in sys.argv[1:]:
        t=Take(name)
        print('Pitch',t.pitch())
        if len(t.crossings)==2:print('Full',t.full(),t.bounds(*t.full()))
