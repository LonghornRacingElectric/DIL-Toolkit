"""Prepare loop-safe, order-tracked recordings from two Orion onboards, COTA and UTA.
All audible layers are sampled. No oscillator bank, added white noise or ready beeps.
"""
from orders import *
from scipy.interpolate import CubicSpline
from source_audio import SOURCE,DIGEST,UTA_SOURCE,UTA_DIGEST
import hashlib,math

# Raw clip times in seconds. Where multiple pieces are used they were checked separately.
# Labels refer to intended playback, not measured CAN torque. Speed, acceleration and
# sound all help classify windows. The GPS isn't used as an absolute shaft tachometer.
CUTS={
    'low':     (960,  [(39.42,41.40)]),
    'pull':    (1800, [(204.98,206.82),(172.26,173.72)]),
    'top':     (3600, [(106.21,108.13),(114.32,116.29),(146.92,148.57),(140.68,141.51)]),
    'lift':    (1950, [(209.84,211.34),(79.49,80.94)]),
    'overrun': (3600, [(104.27,104.92),(109.09,110.02),(118.40,119.25),(145.05,145.71),(141.68,142.14)]),
    'body':    (0,    [(123.32,124.89),(172.16,173.31)]),
    'fan':     (0,    [(273.66,275.29)]),
}
ORDER=13.0
RMS=.131

def raw_clip(a,start,end):
    y=a[round(start*RATE):round(end*RATE)].astype(float).mean(1)
    return y-y.mean()

def filt(x,hp,lp):
    return signal.sosfiltfilt(signal.butter(4,[hp,lp],btype='bandpass',fs=RATE,output='sos'),x)

def reshape_clip(x,start,ref,trace):
    """Resample measured cycle advance to a constant reference pitch."""
    t=np.arange(len(x))/RATE
    f=np.interp(start+t,trace['t'],trace['f0'])
    cum=integrate.cumulative_trapezoid(f,t,initial=0.)
    # Fit a small phase correction at the measured ridge. Ignore uncorrelated intervals.
    z=x*np.exp(-2j*np.pi*cum)
    z=signal.sosfiltfilt(signal.butter(3,12.,fs=RATE,output='sos'),z)
    off=np.gradient(np.unwrap(np.angle(z)))*RATE/(2*np.pi)
    gate=np.clip(np.abs(z)/(.40*np.median(np.abs(z))+1e-9),0,1)
    corr=ndimage.gaussian_filter1d((gate*off.clip(-7.,7.))[::48],8.)
    corrected=f+np.interp(t,t[::48],corr)
    at=integrate.cumulative_trapezoid(corrected,t,initial=0.)/ref
    tout=np.arange(int(at[-1]*RATE))/RATE
    source=np.interp(tout,at,t)
    return CubicSpline(t,x)(source)

def equalize(x,ref,role):
    """Extract order families and a low-level broadband residue. No spectral replacement."""
    pad=round(.11*RATE)
    q=np.pad(x,(pad,pad),mode='reflect')
    f=np.fft.rfftfreq(len(q),1/RATE)
    y=np.fft.rfft(q)
    def bell(center,sigma):return np.exp(-.5*((f-center)/sigma)**2)
    if ref:
        h=f/ref
        amount={'low':.155,'pull':.19,'top':.165,'lift':.175,'overrun':.18}[role]
        ordergain=np.zeros_like(f)
        gains={
            'low':[.67,.91,.93,.81,.81,.78,.7,.65,.6,.51,.49,.4,.43,.35,.32,.3],
            'pull':[.85,1.,1.,1.,.95,.92,.72,.71,.6,.56,.54,.5,.4,.3],
            'top':[1.,.88,.66,.52,.56,.44,.32,.29,.24,.2],
            'lift':[.92,.78,.73,.68,.65,.58,.48,.43,.32,.31],
            'overrun':[1.,.84,.56,.45,.4,.38,.3,.26,.21],
        }[role]
        for k,level in enumerate(gains,1):
            ordergain+=level*bell(k*ref,ref*(.024+.006*k))
        # Keep the lower half-order and broad motor band as well as the dominant line.
        ordergain+=.52*bell(.50*ref,.034*ref)+.52*bell(10/13*ref,.044*ref)
        ordergain+=.28*bell(20/13*ref,.047*ref)
        keep=amount+(1-amount)*ordergain
        # Suppress low-frequency wind and prevent a fixed road resonance sweeping to ultrasound.
        keep*=1-np.exp(-(h/.47)**6)
        keep*=1/(1+(f/(4450 if ref<600 else 3950))**5)
        keep*=1./(1+(f/(7020 if ref<600 else 8150))**12)
    elif role=='fan':
        keep=(1-np.exp(-(f/115)**4))/(1+(f/4050)**6)
        keep*=1-.49*bell(462,14)
    else:
        # Remove the rotating tones from the separately mixed resonant chassis and road sound.
        keep=(1-np.exp(-(f/145)**4))/(1+(f/6000)**5)
        keep*=1-.70*bell(3260,310)
        keep*=1-.35*bell(2700,225)
        for k in range(1,9):
            keep*=1-.83*bell(365*k,26*k**.5)
    return np.fft.irfft(y*keep,n=len(q))[pad:-pad]


def level(x):
    # Slow, bounded gain changes even out isolated wind bursts and GoPro AGC.
    rms=np.sqrt(np.maximum(1e-9,ndimage.uniform_filter1d(x*x,int(RATE*.098))))
    y=x*np.clip((np.median(rms)/rms)**.82,.42,2.25)
    return y/np.sqrt(np.mean(y*y))


def balance(y,ref,role):
    """Keep the relative level of the main orders stable as a loop turns.

    A time-warped run crosses several frame resonances. A sudden change of tone
    colour at constant speed is distracting. Decompose the periodic loop into a
    soft bank of bands. Smooth, bounded gain corrects the slow spectral variation.
    The output still uses only the recorded audio, including its sidebands.
    """
    if role not in ('top','overrun','pull','lift','low'):
        return y
    strength={'top':.90,'overrun':.92,'pull':.65,'lift':.45,'low':.36}[role]
    f=np.fft.rfftfreq(len(y),1/RATE)/ref
    u=np.fft.rfft(y)
    centers=np.array([.53,.78,1.,1.52,2.,2.5,3.,3.51,4.,5.,6.,7.,8.,10.,13.,17.,23.])
    bins=np.interp(f,centers,np.arange(len(centers)))
    out=np.zeros_like(y)
    for i,h in enumerate(centers):
        v=np.maximum(0.,1.-abs(bins-i))
        if not v.any():continue
        s=np.fft.irfft(u*(v*v*(3-2*v)),n=len(y))
        power=ndimage.uniform_filter1d(s*s,int(.061*RATE),mode='wrap')
        power=ndimage.uniform_filter1d(power,int(.042*RATE),mode='wrap')
        mid=np.median(power)
        adjust=(np.maximum(1.e-13,mid)/np.maximum(1.e-13,power))**(.5*strength)
        if role=='top' and h>=3:adjust*=.90
        if role=='overrun' and h>=2.5:adjust*=.71
        out+=s*adjust.clip(.18,3.4)
    amp=ndimage.uniform_filter1d(out*out,int(.09*RATE),mode='wrap')
    amp=ndimage.uniform_filter1d(amp,int(.053*RATE),mode='wrap')
    out*=np.clip((np.mean(amp)/np.maximum(amp,1.e-12))**.4,.54,1.8)
    return out/np.sqrt(np.mean(out**2))

def transition(a,b,n):
    """Smooth splice at a well-correlated phase. Bound cancellation in the overlap."""
    fade=.5-.5*np.cos(np.pi*np.arange(n)/(n-1))
    aa=a[-n:];bb=b[:n]
    corr=float(np.corrcoef(aa,bb)[0,1])
    gain=np.sqrt((1-fade)**2+fade**2+2*max(-.3,corr)*fade*(1-fade))
    cross=(aa*(1-fade)+bb*fade)/gain
    return np.r_[a[:-n],cross,b[n:]]


def match(a,b,n,max_move=.065):
    # Best cross-correlation in a short time span with normalized local energy.
    run=min(len(b),n+round(RATE*max_move))
    score=signal.correlate(b[:run],a[-n:],mode='valid',method='fft')
    norm=np.cumsum(np.r_[0.,b[:run]**2])
    return int((score/np.sqrt(np.maximum(1e-9,norm[n:]-norm[:-n]))).argmax())


def repeatable(chunks):
    buf=chunks[0]
    for rest in chunks[1:]:
        n=min(round(RATE*.115),len(rest)//4,len(buf)//4)
        j=match(buf,rest,n)
        buf=transition(buf,rest[j:],n)
    n=min(round(RATE*.158),len(buf)//5)
    j=match(buf,buf,n,max_move=.14)
    a=buf[j:]
    y=transition(a,a[:n],n)
    y=np.r_[y[-n:],y[n:-n]]
    # The head begins at the last overlap, exactly where the remaining tail ends.
    return y-y.mean()


def generate():
    folders={'COTA':SCRATCH,'UTA':SCRATCH/'uta'}
    traces={k:np.load(v/'order.npz') for k,v in folders.items()}
    sources={k:sound(v)for k,v in folders.items()}
    dest=SCRATCH/'samples';dest.mkdir(exist_ok=True)
    report={'reference_order':ORDER,'sources':{},'samples':{}}
    for name,url,digest in [('COTA',SOURCE,DIGEST),('UTA',UTA_SOURCE,UTA_DIGEST)]:
        trace=traces[name]
        report['sources'][name]=dict(source=url,sha256=digest,
              peak_speed_kmh=float(np.max(np.load(folders[name]/'speed.npy')[:,1])*3.6),
              gps_lookahead_s=float(trace['lag']),onboard_hz_per_mps=trace['rates'][:5].tolist())
    for name,(rpm,cuts) in CUTS.items():
        onboard='UTA' if name in ('top','overrun') else 'COTA'
        trace=traces[onboard];a=sources[onboard]
        ref=rpm*ORDER/60
        buffers=[]
        source_ranges=[]
        for start,end in cuts:
            x=raw_clip(a,start,end)
            x=filt(x,95 if ref else 85,10500)
            if rpm:x=reshape_clip(x,start,ref,trace)
            x=equalize(x,ref,name)
            trim=int(.028*RATE)
            buffers.append(level(x[trim:-trim]))
            if ref:
                sel=(trace['t']>=start)&(trace['t']<end)
                source_ranges.append(np.percentile(trace['f0'][sel],[5,50,95]).round(2).tolist())
        y=balance(repeatable(buffers),ref,name)
        y=np.tanh(.17*y)
        y*=RMS/np.sqrt(np.mean(y*y))
        assert np.max(abs(y))<.91
        f=dest/('orion_'+name+'.wav')
        wavfile.write(f,RATE,(y*32767).round().astype('<i2'))
        dif=np.diff(y)
        seam=abs(y[0]-y[-1])/np.sqrt(np.mean(dif**2))
        assert seam<5.25
        freq=np.fft.rfftfreq(len(y),1/RATE)
        spec=np.abs(np.fft.rfft(y*np.hanning(len(y))))
        fmax=float(freq[spec.argmax()])
        info=dict(name=f.name,onboard=onboard,source_cuts_s=cuts,source_hz_p05_50_95=source_ranges,rpm_anchor=rpm,
                  target_hz=ref,length_s=len(y)/RATE,peak_dbfs=float(db(max(abs(y)))),
                  rms_dbfs=float(db(np.sqrt(np.mean(y*y)))),seam_delta_rms=float(seam),
                  strongest_line_hz=fmax,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
        if ref:
            sel=abs(freq-ref)<.09*ref
            info['tracked_line_hz']=float(freq[sel][spec[sel].argmax()])
        report['samples'][name]=info
        print('%8s  %.3fs  peak %.2f dB  seam %.2fx  peak bin %.2f Hz, reference %.2f Hz'%(name,len(y)/RATE,info['peak_dbfs'],seam,fmax,ref))
    (SCRATCH/'sample_report.json').write_text(json.dumps(report,indent=2))
    return report

if __name__=='__main__':generate()
