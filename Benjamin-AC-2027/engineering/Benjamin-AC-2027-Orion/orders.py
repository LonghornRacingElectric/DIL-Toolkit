"""Track speed-related frequencies in the Orion audio. No position data is exported."""
from source_audio import SCRATCH,RATE
from scipy import signal, ndimage, integrate
from scipy.io import wavfile
import numpy as np
import json

def db(x):return 20*np.log10(np.maximum(np.abs(x),1e-10))

def sound(folder=SCRATCH):
    rate,a=wavfile.read(folder/'source.wav',mmap=True)
    assert rate==RATE and a.shape==((8387584 if folder.name=='uta' else 20946944),2)
    return a

def ref(g,t):return np.interp(t,g[:,0],g[:,1])

def spectrum(a,t0=37.5,t1=295.,hop=.02,nfft=4096):
    n=1920
    x=signal.resample_poly(a[round(t0*RATE):round(t1*RATE)].mean(1),1,3)
    z=np.lib.stride_tricks.sliding_window_view(x,n)[::round(16000*hop)]
    A=abs(np.fft.rfft(z*np.hanning(n).astype('f'),n=nfft,axis=1))/(n/4)
    return t0+np.arange(len(z))*hop+n/32000, np.arange(A.shape[1])*16000/nfft,A

def calibration(a,g):
    t,f,A=spectrum(a,30,298,.056)
    D=db(A)
    white=D-ndimage.uniform_filter1d(D,size=38,axis=1)
    peaks=(A==ndimage.maximum_filter1d(A,5,axis=1))&(white>9)&(D>-58)&(f[None,:]>135)
    k,j=np.nonzero(peaks)
    w=white[k,j]*(10.**(D[k,j]/56))
    scores=[]
    for lag in np.arange(-.7,.71,.02):
        v=ref(g,t[k]+lag)
        good=v>6
        y=f[j[good]]/v[good]
        h=np.histogram(y,range=(0,180),bins=900,weights=w[good])[0]
        sm=ndimage.gaussian_filter1d(h,2)
        scores.append((sm.max(),lag,sm.argmax()/5,sm))
    sc,lag,q,h=max(scores,key=lambda z:z[0])
    peaks=signal.find_peaks(h,distance=14)[0]
    top=[round(float(i*.2+.1),1) for i in peaks[np.argsort(-h[peaks])[:10]]]
    # GPS is a coarse speed prior only. Tone measurements drive the actual retiming.
    return round(float(lag),3),top

def path(t,f,A,fprior,limit=650):
    """Viterbi ridge with speed prior, local whitening, harmonic votes and a slope penalty."""
    R=np.arange(60,limit,2,dtype='f')
    D=db(A)
    base=ndimage.uniform_filter1d(D,size=39,axis=1,mode='nearest')
    score=(D-base-5.0).clip(-6,24)*.072+(D+43).clip(-8,18)*.033
    ridge=-(R[None,:]-fprior[:,None])**2/(np.maximum(34.,fprior*.15)[:,None]**2)
    for h,w in [(1,1.),(2,.55),(3,.26),(4,.22),(5,.24),(6,.17),(7,.115),(8,.09)]:
        pos=R*h/f[1];idx=pos.astype('i4');delta=pos-idx
        w=w*(idx+1<len(f));idx=idx.clip(0,len(f)-2)
        ridge+=w*(score[:,idx]*(1-delta)+score[:,idx+1]*delta)
    # Dynamic program on 2 Hz grid with 20 ms hops.
    r=np.zeros(len(R))
    span=9
    shift=np.arange(-span,span+1)
    back=np.empty(ridge.shape,dtype=np.int8)
    for i,row in enumerate(ridge):
        rolls=np.lib.stride_tricks.sliding_window_view(np.pad(r,(span,span),constant_values=-1e8),2*span+1)
        cost=rolls-.021*shift[None,:]**2
        back[i]=cost.argmax(1)-span
        r=row+cost.max(1)
    j=int(r.argmax())
    best=np.empty(len(t));confidence=np.empty(len(t))
    for i in range(len(t)-1,-1,-1):
        y=ridge[i]
        dy=0.
        if 0<j<len(R)-1:
            dy=np.clip((y[j+1]-y[j-1])/(2*max(.00001,2*y[j]-y[j-1]-y[j+1])),-.5,.5)
        best[i]=R[j]+2*dy
        confidence[i]=y[j]
        j+=int(back[i,j])
    return ndimage.gaussian_filter1d(best,.9),confidence

def analyze(folder=SCRATCH):
    g=np.load(folder/'speed.npy');a=sound(folder)
    uta=folder.name=='uta'
    lag,rates=calibration(a,g)
    print('GPS look-ahead',lag,'s. Spectral peaks per m/s',rates,flush=True)
    t,f,A=spectrum(a,98,160) if uta else spectrum(a)
    v=ref(g,t+lag)
    f0,score=path(t,f,A,rates[0]*v,1100 if uta else 650)
    acc=np.gradient(ndimage.gaussian_filter1d(v,7),.02)
    d=db(A)
    pk=[np.take_along_axis(d,np.minimum(np.rint((f0[:,None]*h+np.arange(-2,3)[None,:]*f[1])/f[1]).astype(int),d.shape[1]-1),axis=1).max(1)
        for h in (1,2,3,4,5,6,7,8)]
    nse=[db(np.sqrt((A[:,(f>i)&(f<j)]**2).mean(1))) for i,j in ((50,145),(160,1000),(1700,4500),(4800,7200))]
    np.savez(folder/'order.npz',t=t,f0=f0,score=score,v=v,acc=acc,pk=np.array(pk).T,noise=np.array(nse).T,lag=lag,rates=rates)
    valid=(v>6)&(score>1.0)
    print('fitted order quantiles as Hz/(m/s)',np.percentile(f0[valid]/v[valid],[10,50,90]),'clean frames',int(valid.sum()))
    print('peak GPS speed',float(v.max()))
    return t,f0,score

if __name__=='__main__':
    analyze()
    analyze(SCRATCH/'uta')
