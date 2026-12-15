"""Driver reference derived from the two existing painted lines and gate positions."""
from survey import *
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as gf, minimum_filter1d
from scipy.interpolate import CubicSpline
from scipy import sparse
from scipy.sparse.linalg import spsolve
def norm(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/np.maximum(norm(x)[:,None],1e-10)
def perp(x):return np.column_stack([-x[:,1],x[:,0]])
def deriv(x,ds=1):return np.gradient(x,ds,axis=0)
def arc(x):return np.r_[0,np.cumsum(norm(np.diff(x,axis=0)))]
def resample(x,ds=.1,smooth=0):
    k=arc(x)
    mask=np.r_[True,np.diff(k)>.0001]
    src=CubicSpline(k[mask],x[mask],axis=0)
    s=np.arange(0,k[-1],ds)
    out=src(s)
    if smooth:out=gf(out,smooth/ds,axis=0,mode='nearest')
    return out
def strip():
    # Ordered samples only. Do not export artwork, surfaces or textures.
    pieces={}
    def trace(parent,name,m,x,t,mat):
        if mat is not None and mat[0]=='Line White' and name[7:11] in ('0001','0002'):
            u=local(x[:,[0,2]])
            pieces[name]=u[:len(u)//10*10].reshape(-1,10,2).mean(1)
    visit(trace)
    x=np.vstack([pieces[v]for v in ['SOBJECT0001_6','SOBJECT0001_7']])
    y=np.vstack([pieces[v]for v in ['SOBJECT0002_7','SOBJECT0002_8']])
    # Exclude the staging and return roads beyond the timed finish.
    a=resample(x,.10,.185)
    b=resample(y,.10,.185)
    a=a[:np.argmin(norm(a-[31,37.8]))]
    dist,ix=cKDTree(b).query(a)
    k=np.arange(len(a))
    good=(a[:,0]>25)|(k>550)
    q=a.copy()
    q[good]=(a[good]+b[ix[good]])/2
    q[~good]+=1.945*perp(unit(deriv(a)))[~good]
    start=np.array([[0,0],[1,-.03],[2,0],[3,.04],[4,.055]])
    r=resample(np.vstack([start,gf(q,3,axis=0)]),.1,.23)
    return r,a,b,dist,good

def curvature(p,ds):
    t=unit(deriv(p,ds))
    return np.einsum('ij,ij->i',deriv(t,ds),perp(t))
def dot(a,b):return np.sum(a*b,axis=1)

def smooth_path(center,gap,outer,inner,step=.86):
    x=resample(center,step,.32)
    r=perp(unit(deriv(x)))
    n=len(r)
    def diff(k):
        mask=np.diff(np.eye(k+1),k,axis=0)[0]
        return sparse.diags(mask,np.arange(k+1),shape=(n-k,n))/step**k
    m1,m2,m3=diff(1),diff(2),diff(3)
    h=m2.T@m2+.008*(m1.T@m1)+6.5*(m3.T@m3)
    target=1.95-gap
    upper=np.minimum(target+.10,distance(x,inner)[0]-gap)
    lower=-np.minimum(target+.10,distance(x,outer)[0]-gap)
    upper[x[:,0]<25]=np.minimum(upper[x[:,0]<25],target)
    assert min(upper)>0 and max(lower)<0
    upper[:6]=.007;lower[:6]=-.007
    axis=[sparse.diags(r[:,i]) for i in (0,1)]
    A=sum(d@h@d for d in axis)+sparse.eye(n)*.00047
    b=-dot(r,h@x)
    A=A.tocsr()
    from scipy.optimize import minimize
    def cost(z):
        t=A@z
        return (.5*t-b)@z,t-b
    sol=minimize(cost,np.zeros(n),jac=True,bounds=list(zip(lower,upper)),method='L-BFGS-B',
                 options={'ftol':1e-10,'gtol':2e-5,'maxiter':1200,'maxcor':14})
    val=sol.x
    assert np.all(val<upper+1e-6) and np.all(val>lower-1e-6)
    return resample(x+val[:,None]*r,.1,.28)
def distance(points,route):
    dist,j=cKDTree(route).query(points)
    return dist,j

def build(gap=1.27,report=True):
    p,d,g=markers()
    ref,a,b,width,used=strip()
    r=smooth_path(ref,gap,a,b)
    c=curvature(r,.1)
    signed=dot(deriv(r),perp(unit(deriv(r))))
    parts=[]
    for key in ('AB_START','TIME_1','TIME_2','AB_FINISH'):
        p0,p1=g[key];a1=dot(r-p0,perp(np.broadcast_to(p1-p0,r.shape)))
        sel=np.flatnonzero(a1[1:]*a1[:-1]<=0)
        u=sel[norm(r[sel]-.5*(p0+p1))<norm(p0-p1)*.5]
        assert len(u)==1,(key,sel,u)
        parts.append(int(u[0]))
    assert np.all(np.diff(parts)>0)
    width=width[used]
    if report:
        print('Length, distances',len(r)*.1,np.array(parts)*.1,'width',np.round(np.percentile(width,[0,1,5,50,95,99,100]),3))
        print('Radius',round(1/max(abs(c[40:-30])),2),'mean step',np.mean(norm(np.diff(r,axis=0))))
        dc,jc=distance(p,r)
        db,jb=distance(r,a)
        du,ju=distance(r,b)
        print('Minimum paint distance',round(db[40:-30].min(),3),round(du[400:-30].min(),3))
        for i in np.argsort(dc)[:6]:print('Cone',i,'at',jc[i]*.1,'distance',round(dc[i],3))
        diagram(r,numbered=False,name='line.png')
    return world(r),np.array(parts)*.1

if __name__=='__main__':build()
