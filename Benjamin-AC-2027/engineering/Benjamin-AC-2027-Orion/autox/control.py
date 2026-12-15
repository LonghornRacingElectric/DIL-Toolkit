"""Preview steering and pedal control. No link to the AC physics force path."""
from path_ax import *
import math
from scipy.signal import find_peaks
def sat(v,low,high):return min(high,max(low,v))
def angle(v):return math.atan2(math.sin(v),math.cos(v))
class Line:
    def __init__(self,opt):
        r,self.gates=build(opt.gap,False)
        self.r=r
        self.s=.1*np.arange(len(r))
        self.tan=unit(deriv(r))
        self.right=perp(self.tan)
        self.head=np.unwrap(np.arctan2(self.tan[:,1],self.tan[:,0]))
        self.tree=cKDTree(r)
        self.k=gf(curvature(r,.1),opt.blur*10)
        self.length=self.gates[-1]
        self.limit=np.where(self.k<0,opt.lat*1.026,opt.lat)
        # Squared-speed envelopes with a combined acceleration budget.
        top=np.minimum(self.limit/np.maximum(abs(self.k),1e-5),(opt.top/3.6)**2)
        top=minimum_filter1d(top,7)
        cap=top.copy()
        for i in range(len(cap)-2,-1,-1):
            reserve=math.sqrt(max(.045,1-(cap[i+1]*self.k[i+1]/self.limit[i+1])**2))
            if opt.drive>0:
                reserve*=1-.33*min(1.,abs(cap[i+1]*self.k[i+1]/self.limit[i+1]))
            cap[i]=min(cap[i],cap[i+1]+.2*opt.slow*reserve)
        cap[0]=.3
        for i in range(1,len(cap)):
            v=math.sqrt(cap[i-1])
            a=min(opt.long,245/max(v,2))
            reserve=math.sqrt(max(.025,1-(cap[i-1]*self.k[i-1]/self.limit[i-1])**2))
            cap[i]=min(cap[i],cap[i-1]+.2*a*reserve)
        cap=gf(cap,6)
        self.v=np.sqrt(cap)
        self.a=.5*deriv(cap,.1)
        self.peaks=find_peaks(np.abs(self.k),height=.024,distance=43)[0]
        self.i=0
    def nearest(self,x,z):
        i=self.i
        a=max(0,i-30);b=min(len(self.r),i+60)
        sub=self.r[a:b]
        j=a+int(np.argmin((sub[:,0]-x)**2+(sub[:,1]-z)**2))
        self.i=j
        u,w=x-self.r[j,0],z-self.r[j,1]
        tx,tz=self.tan[j]
        return j+sat(10*(u*tx+w*tz),-1.,1.),w*tx-u*tz
    def get(self,values,i):
        j=sat(int(i),0,len(values)-2)
        return values[j]+(values[j+1]-values[j])*sat(i-j,0.,1.)
    def show(self):
        for i in self.peaks:
            print('%6.1f  %5.1f m  %5.1f km/h'%(self.s[i],1/self.k[i],3.6*self.v[i]))
class Driver:
    def __init__(self,opt):
        self.opt=opt
        self.route=Line(opt)
        self.cmd=np.zeros(3)
        self.last=0
        self.est=0
    def command(self,o,t):
        opt=self.opt
        path=self.route
        dt=sat(t-self.last,.0001,.025);self.last=t
        x,z,hx,hz=o[3],o[5],o[6],o[7]
        v=o[8]/3.6
        xyz,err=path.nearest(x,z)
        s=.1*xyz
        yaw=o[13]; beta=math.atan2(hx*o[26]-hz*o[25],max(1.,hx*o[25]+hz*o[26]))
        psi=angle(path.get(path.head,xyz)-math.atan2(hz,hx))
        k=path.get(path.k,xyz)
        future=path.get(path.k,xyz+10*(v*opt.lead+.18))
        # Reference heading accounts for the offset to the rear axle and rear lateral slip.
        lateral=sat(v*v*k,-12.4,12.4)
        slip=.00205*lateral*(1+.55*(lateral/12.)**2)
        targetbody=math.atan(.845*k)-slip
        phi=psi-targetbody
        look=opt.look*(2.05+.205*v)
        curvature_cmd=future+1.77*phi/look-1.85*err/(look*look)
        feed=math.atan(1.5494*curvature_cmd)*2.02
        demand=feed+.00225*lateral+.058*(v*k-yaw)
        # Accelerate progressively after the apex. Lift for substantial rear slip.
        aim=path.get(path.v,xyz)
        ax=path.get(path.a,xyz+v*10*opt.advance)
        action=ax+opt.kv*(aim-v)
        pedal=max(0.,action+.14)/min(12.35,262/max(v,1))
        brake=max(0.,-action-.08)/26
        pedal=min(pedal,opt.peak, .61+max(0.,v-14.)*.042,t*1.42)
        stress=0.
        if opt.drive>0:
            # Driver rolls the pedal in as the steering unwinds. Sense rotation
            # from velocity and yaw; do not read tire slip for closed-loop control.
            rear=math.atan2(.845*yaw-v*math.sin(beta),max(v*math.cos(beta),2.))
            self.est+=(rear-self.est)*(1-math.exp(-dt/.050))
            sep=abs(self.est)
            lateral_now=abs(yaw*v)/9.80665
            stress=max(0.,sep-.053)*8.
            room=.562+.0025*max(0.,v-17)-.162*min(1.6,lateral_now)**1.7
            pedal=min(pedal,max(.09,room)*opt.drive)*sat(1-stress,0.,1.)
            demand-=math.copysign(1.14*max(0.,sep-.049),self.est)
        if abs(beta)>.09 and abs(beta-targetbody)>.06:
            pedal*=sat(1.-7.5*(abs(beta-targetbody)-.065),0.,1.)
        if s>path.length+.4:pedal=0; brake=.3
        requested=(sat(pedal,0.,1.),sat(brake,0.,.31),sat(demand,-.99,.99))
        for i,(rate,tau) in enumerate(((4.,.042),(3.4,.03),(opt.slew,opt.tau))):
            delta=(requested[i]-self.cmd[i])*(1-math.exp(-dt/tau))
            self.cmd[i]+=sat(delta,-rate*dt,rate*dt)
            if abs(self.cmd[i])<.0005:self.cmd[i]=0.
        return (s,err,psi,aim,k,v*k,future,ax,beta,targetbody,demand,stress)
