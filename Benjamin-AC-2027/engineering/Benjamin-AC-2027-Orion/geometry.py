"""Bind the Orion outer shell, dashboard and wheels to Benjamin's existing AC rig."""
from cad import *
from common import V,XF,XR,R,K,ID
from kn5 import Scene,Mesh,Node,transform
from finishes import PALETTE,uv_atlas,materials
from reduce_mesh import WHEELS
from collections import defaultdict

# CAD wheel hub at the grip midplane. CAD shaft points forward and down, 27.85 deg.
STEER=np.array([0,.509,XF-.328])
ANGLE=27.85
EYE=(0.,.805,XF-.817)
def world(x):
    return x[:,[1,2,0]]+np.array([0,0,XF])
def corner_pos(c):
    j=int(c[1]=='R')
    return np.array([(1 if c[0]=='L' else -1)*V[('front','rear')[j]]['track']/2,
                     R-V['Fz'][2*j]/K, [XF,XR][j]])


def subset(x,t,n,sel):
    idx,ix=np.unique(t[sel].flatten(),return_inverse=True)
    return x[idx],ix.reshape(-1,3),n[idx]


class Batch:
    """Group by AC transform and shader. Each moving target keeps its own origin."""
    def __init__(self,lod):
        self.lod=lod
        self.sc=Scene()
        materials(self.sc,lod)
        self.root=self.sc.root
        self.body=self.root.child('CHASSIS')
        self.nodes={'CHASSIS':self.body,'B27_PILOT':self.root.child('B27_PILOT')}
        self.by=defaultdict(list)
        self.originals=[]
        self.mounts={}
        self.body.child('FUEL_CAP',(0,.44,-.375))
        for c in ('LF','RF','LR','RR'):
            for label in ('WHEEL','SUSP'):
                k=label+'_'+c
                self.nodes[k]=self.root.child(k,corner_pos(c))
        for level in ['HR','LR']:
            ck='COCKPIT_'+level;st='STEER_'+level
            self.nodes[ck]=self.root.child(ck)
            self.nodes[st]=self.nodes[ck].child(st,STEER,pitch=ANGLE)

    def add(self,node,color,x,t,n,uv=None,mat='trim'):
        if not len(t):return
        if isinstance(node,Node):node=node.name
        if uv is None:
            uv=uv_atlas(color,len(x))
        if mat in ('alloy','fabric','glass') and self.lod==2:mat='trim'
        self.by[node,mat].append((x,n,uv,t))

    def proc(self,node,color,mat='trim'):
        m=Mesh(mat,'temporary')
        self.originals.append((node,color,m))
        return m

    def finish(self):
        for node,color,m in self.originals:
            for x,n,uv,t in m.parts:self.add(node,color,x,t,n,mat=m.mat)
        counts=[]
        for (node,mat),batches in self.by.items():
            name=node+'_'+mat
            ix=0;count=0
            for x,n,u,t in batches:
                assert len(x)<65535 and np.isfinite(x).all() and np.isfinite(u).all()
                assert np.isfinite(n).all() and np.all(np.linalg.norm(n,axis=1)>.91)
                if count==0 or count+len(x)>64000:
                    m=self.nodes[node].mesh(mat,name if not ix else f'{name}_{ix}')
                    ix+=1;count=0
                m.parts.append((x,n,u,t))
                count+=len(x)
        def walk(node):
            if isinstance(node,Node):
                for c in node.children:walk(c)
            else:
                v,t=node.data()
                counts.append((node.name,node.mat,len(v),len(t)))
        walk(self.root)
        used={q[1] for q in counts}
        for m in list(self.sc.materials):
            if m not in used:
                del self.sc.materials[m]
                del self.sc.images[m+'.dds']
        return counts

    def body_shell(self,x,t,n):
        # The two halves of the open CAD skin have different winding.
        # Test against the local envelope before constructing the inner face.
        mid=x[t].mean(1);norm=n[t].mean(1)
        radial=np.c_[np.maximum(0.,mid[:,0]-.715),mid[:,1],mid[:,2]-.314]
        flip=(radial*norm).sum(1)<0
        tt=[];xx=[];nn=[];offset=0
        for mask,sign in ((flip,-1),(~flip,1)):
            a,c,d=subset(x,t,n,mask)
            tt.append((c if sign==1 else c[:,::-1])+offset)
            nn.append(d*sign);xx.append(a);offset+=len(a)
        x=np.vstack(xx);t=np.vstack(tt);n=np.vstack(nn)
        mid=x[t].mean(1);norm=n[t].mean(1)
        if self.lod<2:self.add('CHASSIS','rubber',world(x),t[:,::-1],-n[:,[1,2,0]])
        top=(mid[:,0]>-.08)&(mid[:,2]>.345)&(abs(mid[:,1])<.242)&(norm[:,2]>.41)
        side=(abs(mid[:,1])>.10)&(abs(norm[:,1])>.31)&~top
        # Continue the carbon finish over the turned-under nose. The centre
        # strip uses the same material as the undertray, avoiding mirrored UVs.
        tip=(mid[:,0]>.65)&(abs(mid[:,1])>.055)&(abs(norm[:,1])>.22)
        side|=tip&~top
        for mask,mat in [(top,'top'),(side,'side'),(~(top|side),'trim')]:
            v,idx,no=subset(x,t,n,mask)
            if mat=='top':
                uv=np.c_[.5+v[:,1]/.5,(v[:,0]+.055)/1.05]
            elif mat=='side':
                uv=np.c_[np.where(v[:,1]>0,(.975-v[:,0])/1.93,(v[:,0]+.955)/1.93),np.clip((.624-v[:,2])/.57,.003,.997)*.5+(v[:,1]<0)*.5]
            else:uv=None
            self.add('CHASSIS','graphite',world(v),idx,no[:,[1,2,0]],uv.clip(.002,.998) if uv is not None else None,mat)

    def wing(self,p,x,t,n):
        i=p.i;mat='carbon';color='graphite'
        if i==2001:
            mat='blade'
            uv=np.c_[.5-x[:,1]/.907,(1.066-x[:,2])/.18]
        elif i in (2005,2088,2095,1896,1949,2045,2124):
            mat='alloy';color='aluminum';uv=None
        else:
            uv=np.c_[x[:,1]+.77*x[:,0],x[:,0]+1.23*x[:,2]]*6
        if mat in ('plate','blade'):uv=uv.clip(.003,.997)
        self.add('CHASSIS',color,world(x),t,n[:,[1,2,0]],uv,mat)

    def mount(self,p,x,t,n):
        if p.i in WHEELS:c=WHEELS[p.i]
        else:c=('L' if x[:,1].mean()>0 else 'R')+('F' if x[:,0].mean()>-.8 else 'R')
        origin,mat=self.mounts[c]
        loc=(x-origin)@mat
        no=n@mat
        if p.i in WHEELS:
            # Rim well follows the 7 inch Benjamin rim, with no camber baked into it.
            scale=np.array([1.,V['tire']['RIM_WIDTH']/.1905,1.])
            loc*=scale
            no=unit(no/scale)
            color='rim';node='WHEEL'
        elif 'hub assembly' in p.line or 'rotor' in p.name.lower():
            color='silver' if 'rotor' in p.name.lower() else 'brass' if 'nut' in p.name.lower() else 'aluminum'
            node='WHEEL'
        else:
            color='red' if 'brembo' in p.line else 'titanium'
            node='SUSP'
        self.add(node+'_'+c,color,loc[:,[1,2,0]],t,no[:,[1,2,0]],mat='alloy')

    def cockpit(self,p,x,t,n,level):
        i,k=p.i,p.k;v=world(x);no=n[:,[1,2,0]]
        if p.src=='rim':
            rot=transform(pitch=ANGLE)[:3,:3].T
            v=(v-STEER)@rot;no=no@rot
            node='STEER_'+level
            color={1:'graphite' if k else 'titanium',2:'orange',10:'rubber'}.get(i,
                ('cyan' if k else 'aluminum') if i in (3,7) else ('button' if k==3 else 'silver'))
            if i==1 and k==1 and level=='HR':
                self.add(node,None,v,t,no,v[:,:2]*11,'carbon')
                return
        else:
            node='COCKPIT_'+level
            color={1:'red' if k==0 else 'graphite',900:'egold',902:'red',903:'cyan'}.get(i,'black')
        self.add(node,color,v,t,no)

    def ordinary(self,p,x,t,n):
        i,k=p.i,p.k
        name=p.name.lower()
        if i in (28,36,47):
            if i==47:
                # Cylindrical UVs keep the visor edge independent of triangulation.
                a=.5+np.arctan2(x[:,1],x[:,0]+.876)/math.tau
                u=np.c_[a, (.932-x[:,2])/.295]
                seam=np.ptp(a[t],axis=1)>.5
                for flip in (False,True):
                    ind,tr=np.unique(t[seam==flip].ravel(),return_inverse=True)
                    uv=u[ind].copy()
                    if flip:uv[uv[:,0]<.5,0]+=1
                    self.add('B27_PILOT',None,world(x[ind]),tr.reshape(-1,3),n[ind][:,[1,2,0]],uv,'helmet')
                return
            col='belt' if i==36 else 'suit'
            self.add('B27_PILOT',col,world(x),t,n[:,[1,2,0]],mat='fabric')
            return
        if 'Unsprung' in p.assy:
            self.mount(p,x,t,n);return
        if i==2136:self.body_shell(x,t,n);return
        if i>=1876:self.wing(p,x,t,n);return
        mat='trim';col='graphite'
        if i==50:col='tubing'
        elif i==26:col='rubber' if k==0 else 'graphite'
        elif i==14:col='pad'
        elif i in (550,552):col='red' if k==0 else 'black'
        elif 'Suspension' in p.assy or 'shaft' in name:
            # Match the outboard end of each link to the rendering hub, preserving inboard pickup locations.
            front=x[:,0].mean()>-.775
            target=corner_pos('LF' if front else 'LR')
            w=np.clip((np.abs(x[:,1])-.355)/.204,0,1)
            x=x.copy()
            x[:,1]+=np.sign(x[:,1])*w*(target[0]-.60605)
            x[:,2]+=w*(target[1]-.200)
            if 'spring' in name:col='spring'
            elif 'apex' in name or 'rod' in name or 'shaft' in name:col='black'
            elif 'body-' in name and p.rgb[2]<.09:col='brass';mat='alloy'
            else:col='silver' if np.mean(p.rgb)>.63 else 'titanium';mat='alloy'
        elif 'Drivetrain' in p.assy:
            mat='alloy';col='piston' if 'shield' in name else 'titanium' if k else 'aluminum'
        elif 'Thermals' in p.assy:col='black' if 'tube' in name else 'titanium'
        elif 'Battery' in p.assy:col='titanium'
        elif np.mean(p.rgb)>.55:col='aluminum';mat='alloy'
        self.add('CHASSIS',col,world(x),t,n[:,[1,2,0]],mat=mat)

    def read_cad(self,parts):
        from panels import panels,SKIP
        panels(self,parts)
        index={p.key.replace(':','_'):p for p in parts}
        for i,c in WHEELS.items():
            m=index[f'main_{i}_0'].matrix
            # Remove the static CAD camber. The game animates camber and steering.
            a=m[:3,2]*np.sign(m[1,2])
            axis=np.array([1.,0,0])
            mat=np.column_stack([axis,a,unit(np.cross(axis,a))])
            self.mounts[c]=(m[:3,3],mat)
        for j in sorted({self.lod,min(2,max(1,self.lod))}):
            with np.load(TMP/f'lod{j}.npz') as src:
                for key in [k[:-2] for k in src.files if k.endswith('_v')]:
                    part=index[key]
                    if part.src=='main' and (j!=self.lod or part.i in SKIP):continue
                    x,t,n=src[key+'_v'].astype(float),src[key+'_t'],src[key+'_n'].astype(float)
                    if part.src=='main':self.ordinary(part,x,t,n)
                    else:
                        if j==self.lod and self.lod==0:self.cockpit(part,x,t,n,'HR')
                        if j==max(1,self.lod):
                            self.cockpit(part,x,t,n,'LR')
                            if self.lod==1:self.cockpit(part,x,t,n,'HR')
