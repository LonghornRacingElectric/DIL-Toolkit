"""Autocross handling measurements and course compliance screening from one AC run."""
from path_ax import *
import sys,json
from scipy.signal import find_peaks

def series(q,fields):return np.column_stack([q[c] for c in fields.split()])
def number(x):return round(float(x),4)
def dump(path,v):path.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def smooth(x,t,s=.032):
    u=np.arange(t[0],t[-1]+.00001,.004)
    return np.interp(t,u,gf(np.interp(u,t,x),s/.004))
def rate(x,t,sg=.035):
    u=np.arange(t[0],t[-1]+.00001,.004)
    return np.interp(t,u,gf(np.interp(u,t,x),sg/.004,order=1)/.004)
def gate_time(X,t,G):
    a,b=G
    z=(b[0]-a[0])*(X[:,1]-a[1])-(b[1]-a[1])*(X[:,0]-a[0])
    i=np.flatnonzero(z[1:]*z[:-1]<0)
    i=i[norm(X[i]-.5*(a+b))<.5*norm(a-b)]
    if not len(i):return None
    j=i[0]
    return float(t[j]+(t[j+1]-t[j])*(z[j]/(z[j]-z[j+1])))

class Pass:
    def __init__(self,name):
        self.r=TEMP/name
        self.name=name
        self.opt=json.loads((self.r/'options.json').read_text())
        self.run=json.loads((self.r/'run.json').read_text())
        self.q=q=np.genfromtxt(self.r/'drive.csv',delimiter=',',names=True,dtype=float)
        self.s=s=q['progress_m'];self.t=t=q['t']
        self.v=v=q['kmh']/3.6
        self.pos=series(q,'x z');self.local=local(self.pos)
        self.hr=h=unit(series(q,'hx hz'));self.right=perp(h)
        vel=series(q,'vx vz')
        self.yaw=q['yaw_rad_s']
        self.beta=np.arctan2(dot(self.right,vel),np.maximum(1,dot(h,vel)))
        self.body=np.rad2deg(self.beta)
        self.vx=dot(h,vel)
        self.psi=np.rad2deg(q['heading_rad'])
        acc=np.column_stack([rate(cur,t) for cur in vel.T])/9.80665
        self.ax=dot(acc,h);self.ay=dot(acc,self.right)
        self.G=norm(acc)
        self.k=series(q,'rl_kappa rr_kappa')
        self.w=series(q,'rl_omega rr_omega')
        self.alpha=np.rad2deg(series(q,'fl_alpha fr_alpha rl_alpha rr_alpha'))
        self.fz=series(q,'fl_Fz fr_Fz rl_Fz rr_Fz')
        self.af=(abs(self.alpha[:,:2])*self.fz[:,:2]).sum(1)/np.maximum(1,self.fz[:,:2].sum(1))
        self.ar=(abs(self.alpha[:,2:])*self.fz[:,2:]).sum(1)/np.maximum(1,self.fz[:,2:].sum(1))
        self.slipgap=self.ar-self.af
        self.dir=np.sign(q['path_curvature'])
        self.outward=-self.dir*self.body
        self.yawerr=np.rad2deg(self.dir*(self.yaw-q['aim_yaw']))
        self.rbeta=np.rad2deg(np.arctan2(dot(self.right,vel)-.845*self.yaw,np.maximum(1,self.vx)))
        self.cones,self.d,g=markers()
        self.gates={name:gate_time(self.local,t,G) for name,G in g.items()}
        self.tm=None if None in self.gates.values() else self.gates['AB_FINISH']-self.gates['AB_START']
        if self.tm is not None:
            self.inrun=(t>=self.gates['AB_START'])&(t<=self.gates['AB_FINISH'])
        else:
            self.inrun=(s>=self.run['markers'][0])&(s<=self.run['markers'][-1])
    def check(self):
        # Conservative clearance in plan view. The wide rectangle encloses the
        # wings, straight wheels and approximate steered front tire envelope.
        d,idx=cKDTree(world(self.cones)).query(self.pos,k=12)
        x=world(self.cones[idx])-self.pos[:,None,:]
        a=np.einsum('ijk,ik->ij',x,self.hr)
        b=abs(np.einsum('ijk,ik->ij',x,self.right))
        m=np.maximum(-1.08-a,a-1.81)
        def gap(w):
            c=b-w
            return (np.hypot(np.maximum(0,c),np.maximum(0,m))+np.minimum(0,np.maximum(m,c))
                 -.5*norm(self.d[idx][...,[0,2]]))
        actual=gap(.738);wide=gap(.821)
        self.cone=actual.min(1)
        self.safe=wide.min(1)
        self.cid=idx[np.arange(len(idx)),np.argmin(wide,1)]
        self.nearest=np.full(len(self.d),1000.)
        np.minimum.at(self.nearest,idx,wide)
        self.pairs=[]
        centers=np.where((self.d[:,1]>.296)&(self.d[:,1]<.308))[0]
        # Verify each cone in the vicinity of the pass, including flying start and runoff.
        for i in centers:
            dx=self.cones[i]-self.local
            j=np.argmin((dx*dx).sum(1))
            if self.s[j]>self.run['markers'][-1]+2 or j==len(dx)-1:continue
            a=dx[j]@perp(unit(self.hr@ROT)[[j]])[0]
            self.pairs.append((i,self.s[j],a,self.nearest[i]))
    def stats(self,verbose=True):
        self.check()
        q=self.q;t=self.t;s=self.s
        ok=(self.inrun if self.inrun.sum()>50 else self.v>2)
        i=np.where(ok)[0]
        def maxat(v):return i[np.argmax(v[i])]
        def peak(v):return number(max(v[ok]))
        bs=maxat(self.outward)
        j=maxat(abs(self.ay))
        vals=dict(timed_s=self.tm,passed_gates=self.gates,progress_m=number(s[-1]),top_kmh=peak(q['kmh']),
          peak_lateral_g=peak(abs(self.ay)),peak_total_g=peak(self.G),peak_accel_g=peak(self.ax),peak_brake_g=peak(-self.ax),
          rear_kappa_max=peak(self.k.max(1)),rear_both_kappa_max=peak(self.k.min(1)),max_outward_deg=peak(self.outward),
          max_rear_alpha_deg=peak(self.ar),max_front_alpha_deg=peak(self.af),
          max_steer_deg=peak(abs(q['steer_deg'])),max_error_m=peak(abs(q['lateral_m'])),
          min_cone_wide_m=number(min(self.safe)),min_cone_m=number(min(self.cone)),
          flagged_objects=int(np.sum(self.nearest<0)),off=int(q['wheels_out'].max()),max_collision=number(q['collision'].max()),
          min_grip=number(np.min(series(q,'fl_grip fr_grip rl_grip rr_grip')[ok])),
          max_throttle=peak(q['gas']),max_rpm=peak(q['rpm']),max_brake=peak(q['brake']),
          above_1g_s=number(np.dot(np.gradient(t),(abs(self.ay)>1.)&ok)),max_stamp_diff_ms=number(max(abs((q['stamp']-q['sim_ms'])-np.median(q['stamp']-q['sim_ms'])))))
        if verbose:
            print(self.name,'clock(s)',{k:None if v is None else round(v,3) for k,v in self.gates.items()})
            print({k:v for k,v in vals.items() if k!='passed_gates'})
            for i in [j,bs,maxat(self.ar),maxat(self.k.max(1))]:self.point(i)
            ids=find_peaks(-self.safe,distance=42,prominence=.2)[0]
            print('Tightest cone, id / station / estimated margin:',', '.join('%d / %.1f / %.2f'%(self.cid[i],s[i],self.safe[i])for i in sorted(ids,key=lambda i:self.safe[i])[:10]))
        dump(self.r/'audit.json',vals)
        return vals
    def point(self,i):
        q=self.q
        print('%6.2fs  %6.1fm v %.1f / %.1f e%+.2f  h%+.1f G %.2f B %.2f  (%+.2f %+.2f)g  k %.1f/%.1f  a %.1f/%.1f  beta %+.1f  yaw %+.1f/%+.1f'%(
             self.t[i],self.s[i],q['kmh'][i],3.6*q['target_mps'][i],q['lateral_m'][i],q['steer_deg'][i],q['gas'][i],q['brake'][i],self.ax[i],self.ay[i],*self.k[i]*100,
             self.af[i],self.ar[i],self.body[i],np.rad2deg(self.yaw[i]),np.rad2deg(q['aim_yaw'][i])))
if __name__=='__main__':
    for name in sys.argv[1:]:Pass(name).stats()
