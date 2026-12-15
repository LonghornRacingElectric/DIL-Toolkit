"""Compare an actual AC playback capture with the DIL's rpm and the Lua event timelines.
Pass the AC-only WAV captured during the probe sweep and the name of the run.
No system recording APIs or device changes. Discard captures containing unrelated audio.
"""
from pathlib import Path
from cad import TMP,HERE
from samples import db,ORDER,CUTS
from common import dump,sha
from scipy.io import wavfile
from scipy import signal,ndimage
import numpy as np
import csv,json,sys


def read(cr):
    log=(cr/'custom_shaders_patch.log').read_text(encoding='utf8',errors='replace')
    parts=[np.fromstring(line.split('B27SOUND,')[-1],sep=',') for line in log.splitlines() if 'B27SOUND,' in line]
    x=np.array(parts)
    assert x.shape[1]==49 and np.isfinite(x).all() and np.all(np.diff(x[:,0])>0)
    return x,x[:,7:].reshape(len(x),7,-1)


def timelines(x,e):
    dt=np.diff(x[:,0])
    duration=e[0,:,3]
    # Actual file positions from each live channel wrap at the end of the clip.
    pos=np.unwrap(e[:,:,2]/duration*np.pi*2,axis=0)*duration/(2*np.pi)
    pred=np.cumsum(dt[:,None]*e[:-1,:,1],0)
    results={}
    for j,name in enumerate(CUTS):
        actual=pos[-1,j]-pos[0,j]
        expected=pred[-1,j]
        times=e[:,j,0]>.025
        assert np.all(e[:,j,4:]==1) and times.sum()>9
        assert abs(actual/expected-1)<.007
        results[name]=dict(length_s=float(duration[j]),expected_advance_s=float(expected),
            actual_advance_s=float(actual),error_pct=float(100*(actual/expected-1)),
            active_peak_volume=float(e[:,j,0].max()),pitch_while_active=np.round(np.percentile(e[times,j,1],[0,100]),4).tolist(),
            all_playing=True,all_in_range=True)
    drive=(x[:,2]>4200)&(x[:,5]>.8)
    coast=(x[:,2]>4200)&(x[:,5]<.02)&(x[:,4]<.025)
    assert np.median(e[drive,2,0])>.25 and np.median(e[drive,4,0])<.01
    assert np.median(e[coast,4,0])>.15 and np.median(e[coast,2,0])<.01
    return results


def pitch(x,clip,fs):
    """Fit ONE recording-start offset, without changing the timescale or the order.

    85 ms Hann window, 10 ms hops. Evaluate every 20 ms, above 650 rpm.
    Take the strongest local line within 28 bins (~164 Hz) on either side of
    the predicted 13th order. Keep outliers even if a different harmonic wins.
    """
    assert fs==24000 and clip.ndim==2 and clip.shape[1]==2
    start=x[x[:,5]>.03,0][0]
    u=x[:,0]-start
    wave=clip.mean(1)
    f,t,w=signal.stft(wave,fs=fs,nperseg=2048,noverlap=2048-240,nfft=4096)
    A=db(w)
    white=A-ndimage.uniform_filter1d(A,39,axis=0)
    sec=np.arange(0.,u[x[:,2]>400][-1],.02)
    rpm=np.interp(sec,u,x[:,2])
    target=rpm*ORDER/60
    ok=rpm>650
    def grade(delta,h):
        idx=np.round((sec+delta)/.01).astype(int).clip(0,len(t)-1)
        centres=np.round(target/f[1]*h).astype(int)
        return white[centres+np.arange(-2,3)[:,None],idx].max(0)
    deltas=np.arange(.2,min(6,t[-1]-sec[-1]),.01)
    scores=np.array([np.mean((grade(d,1)+grade(d,2)*.45+grade(d,3)*.35)[ok])for d in deltas])
    offset=deltas[scores.argmax()]
    tr=np.round((sec+offset)/.01).astype(int)
    p=np.rint(target/f[1]).astype(int)
    bins=(p+np.arange(-28,29)[:,None]).clip(0,len(f)-1)
    near=A[bins,tr]
    i=bins[near.argmax(0),np.arange(len(p))]
    a,b,c=[A[(i+dd).clip(0,len(f)-1),tr] for dd in (-1,0,1)]
    observed=(i+np.clip(.5*(c-a)/np.maximum(1.e-6,2*b-a-c),-.5,.5))*f[1]
    error=100*abs(observed-target)/np.maximum(1.,target)
    result=dict(single_alignment_s=float(offset),analysed_windows=int(ok.sum()),rpm_cutoff=650,
        median_abs_pct=float(np.median(error[ok])),p95_abs_pct=float(np.percentile(error[ok],95)),
        pct_within_5=float(100*np.mean(error[ok]<=5)),bin_spacing_hz=float(f[1]),search_half_width_hz=float(f[1]*28))
    assert result['pct_within_5']>=90 and result['median_abs_pct']<1.5
    data=np.c_[sec,sec+offset,rpm,np.interp(sec,u,x[:,3]),target,observed,error,ok.astype(int)]
    return result,data


def evaluate(cr,raw,reports,media):
    x,e=read(cr)
    stamps=timelines(x,e)
    fs,clip=wavfile.read(raw)
    assert clip.dtype=='int16' and np.max(np.abs(clip.astype('i4')))<32767
    c=clip.astype('f8')/32768.
    result,points=pitch(x,c,fs)
    reports.mkdir(exist_ok=True);media.mkdir(exist_ok=True)
    # The public listening example has one constant gain, trimmed ends and 65 ms fades.
    # It is never used to create the in-game loops.
    a=max(0.,result['single_alignment_s']-.67)
    b=min(len(c)/fs,result['single_alignment_s']+11.7)
    sample=c[round(a*fs):round(b*fs)].copy()
    gain=.61/abs(signal.resample_poly(sample,4,1,axis=0)).max()
    sample*=gain
    ramp=np.linspace(0,1,int(fs*.065))[:,None]
    sample[:len(ramp)]*=ramp;sample[-len(ramp):]*=ramp[::-1]
    f=media/'Benjamin-in-AC.wav'
    wavfile.write(f,fs,np.rint(sample*32767).astype('<i2'))
    np.savetxt(reports/'ac_pitch.csv',points,delimiter=',',fmt='%.7g',
        header='from_gas_s,capture_s,ac_rpm,speed_kmh,target_hz,measured_peak_hz,abs_error_pct,used',comments='')
    cols=['app_time_s','ac_time_ms','rpm','kmh','effort','gas','brake']+[f'{n}_{k}'for n in CUTS for k in ('gain','pitch','file_s','duration_s','playing','in_range')]
    np.savetxt(reports/'ac_audio_events.csv',x,header=','.join(cols),fmt='%.8g',delimiter=',',comments='')
    rep=dict(session=cr.name,sample_rate=fs,raw_capture_sha256=sha(raw),peak_kmh=float(x[:,3].max()),
       peak_rpm=float(x[:,2].max()),rows=len(x),timeline=stamps,pitch=result,
       preview=dict(sha256=sha(f),gain_db=float(db(gain)),trim_s=[a,b],fade_s=.065),
       note='This checks playback against simulated RPM. No microphone calibration or Benjamin acoustic measurement.')
    dump(reports/'ac_audio.json',rep)
    print(result)
    return rep

if __name__=='__main__':evaluate(TMP/'runs'/sys.argv[1],Path(sys.argv[2]),HERE/'reports',HERE/'media')
