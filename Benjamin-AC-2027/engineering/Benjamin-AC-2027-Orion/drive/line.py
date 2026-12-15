"""Create a conservative target line and speed profile from AC's live track spline."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d as ga, minimum_filter1d
from scipy.spatial import cKDTree

def smooth(x,width):
    return ga(x,width*2,axis=0,mode='wrap')

def deriv(x):
    return (np.roll(x,-1,axis=0)-np.roll(x,1,axis=0))

class Course:
    def __init__(self,path,lat=8.6,long=5.9,slow=7.0,top=129,blend=.24):
        assert 4500<len(path)<5300 and np.isfinite(path).all()
        self.n=len(path)
        self.raw=path
        x=path[:,[0,2]].astype(float)
        tan=deriv(smooth(x,3.2))
        tan/=np.linalg.norm(tan,axis=1)[:,None]
        right=np.c_[-tan[:,1],tan[:,0]]
        offset=(path[:,4]-path[:,3])*.5
        self.ctr=x+right*smooth(offset,5.)[:,None]*blend
        self.x=smooth(self.ctr,1.15)
        self.tree=cKDTree(self.x)
        f=deriv(smooth(self.x,4.1));df=deriv(f)
        cv=(f[:,0]*df[:,1]-f[:,1]*df[:,0])/np.linalg.norm(f,axis=1)**3
        self.k=cv
        tang=deriv(self.x)
        seg=np.linalg.norm(tang,axis=1)
        self.f=tang/seg[:,None]
        self.right=np.c_[-self.f[:,1],self.f[:,0]]
        # Reserve combined-slip margin in bends and smooth entries and exits.
        v=np.minimum(np.sqrt(lat/np.maximum(np.abs(cv),.0001)),top/3.6)
        v=minimum_filter1d(v,17,mode='wrap')
        cap=v**2
        for _ in range(2):
            for i in range(self.n-1,-1,-1):
                lim=np.sqrt(max(.18,1-(cv[i]*cap[i]/(lat*1.085))**2))
                cap[i]=min(cap[i],cap[(i+1)%self.n]+slow*seg[i]*lim)
            for i in range(self.n):
                lim=np.sqrt(max(.20,1-(cv[i]*cap[i]/(lat*1.085))**2))
                cap[i]=min(cap[i],cap[i-1]+long*seg[i]*lim)
        self.v=np.sqrt(smooth(cap,3.7))
        self.accel=smooth(.5*deriv(self.v**2)/seg,1.8)
    def index(self,pos):
        k=int(self.tree.query(pos)[1])
        return (k+np.clip(np.dot(pos-self.x[k],self.f[k])*2,-1.,1.))%self.n
    def pick(self,array,k):
        j=int(k);w=k-j
        return (1-w)*array[j%self.n]+w*array[(j+1)%self.n]

def driver(route,p,speed,cmd,dt,elapsed):
    pos=np.array([p[105],p[107]],float)
    look=np.array([p[108],p[110]],float)
    look/=np.linalg.norm(look)
    right=np.array([-look[1],look[0]])
    k=route.index(pos)
    f=route.pick(route.f,k)
    e=np.dot(pos-route.pick(route.x,k),np.array([-f[1],f[0]]))
    psi=np.arctan2(np.dot(f,right),np.dot(f,look))
    ahead=4.4+.265*speed
    d=route.pick(route.x,k+ahead*2)-pos
    # Stay in the grid slot as we launch. Merge progressively over 48 metres.
    if elapsed<5.0:
        along=k*.5
        if along>2100:along-=route.n*.5
        u=np.clip((along+5.+ahead)/48.,0.,1.)
        d-=route.pick(route.right,k+ahead*2)*(1.63*(1.-u*u*(3.-2.*u)))
    # Positive steering turns toward (-look.z, look.x) in AC's horizontal plane.
    curve=2.*np.dot(d,right)/max(np.dot(d,d),4.)
    tangent=route.pick(route.k,k+speed*.10)
    yaw=-float(p[116])
    # Wheelbase / normalized handwheel angle. A small yaw-rate feedback
    # damps the onset of yaw without changing the dynamics.
    steer=3.13*curve + .034*(speed*tangent-yaw)
    desired=route.pick(route.v,k)
    acceleration=route.pick(route.accel,k+speed*.16)
    u=acceleration+2.45*(desired-speed)
    gas=max(0.,u+.15)/min(12.55,253./max(1.,speed))
    gas=min(gas, .51+max(0.,speed-20.)*.028,.91,elapsed*.62)
    brake=np.clip((-u-.16)/26.,0.,.305)
    slew=dt*np.array([2.8,2.7,1.25])
    demand=np.array([gas,brake,np.clip(steer,-.72,.72)])
    tau=np.array([.062,.041,.047])
    req=(demand-cmd)*(1.-np.exp(-dt/tau))
    cmd+=np.clip(req,-slew,slew)
    if cmd[0]<.001:cmd[0]=0.
    if cmd[1]<.001:cmd[1]=0.
    return k/2,e,psi,desired,curve,yaw,tangent
