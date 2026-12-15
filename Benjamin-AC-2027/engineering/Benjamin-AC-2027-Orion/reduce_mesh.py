"""Reduce CAD tessellation in metres. Keep part ownership until fitting and batching."""
from cad import *
import subprocess

WHEELS={413:'LF',492:'RF',512:'LR',530:'RR'}
# Control where geometric accuracy matters most. Number of triangles per primitive.
def target(p,vis,lod):
    # Spend the near budget on the nose, front suspension and controls.
    # Reduce the static rear package and the back facets of the wheels first.
    budget=target_raw(p,vis,lod)
    if budget==0 or lod==2:return budget
    i=p.i
    if lod==1:factor=.84
    elif p.src=='rim':factor=.90
    elif p.src=='dash':factor=.72
    elif i in WHEELS:factor=.68
    elif i==2136:factor=.68
    elif i==26:factor=.46
    elif i==50:factor=.64
    elif i==47:factor=.80
    elif 'Unsprung' in p.assy:factor=.47
    elif 'Thermals' in p.assy or 'Drivetrain' in p.assy or 'Battery' in p.assy:factor=.35
    elif 'Suspension' in p.assy:
        factor=.54 if p.center[0]<-.70 else .78
    elif 'AER' in p.assy:factor=.67
    else:factor=.67
    return max(12,round(factor*budget))

def target_raw(p,vis,lod):
    if not candidate(p):return 0
    if p.src=="main" and p.i in {1879,1880,1897,1907,1917,1918,1932,1938,2010,2061,2062,2081,2082,2087,2091}:return 0
    i,k=p.i,p.k
    ex,eye,tot=vis[p.key]
    v=max(ex,.52*eye)
    near=lod==0
    medium=lod==1
    def tier(*a):return a[lod]
    n=p.name.lower()
    if p.src=='rim':
        if i==1:return tier(1300 if k==1 else 380,170,0)
        if i==2:return tier(500,40,0)
        if i==10:return tier(1850,360,0)
        if i==9:return 0
        if i in (3,7):return tier(96,12,0)
        return tier(90 if k>=2 else 0,0,0)
    if p.src=='dash':
        if i==898:return tier(1250,170,0)
        if i==902:return tier(320,50,0)
        if i in (1,900,903):return tier(160,0,0)
        return 0
    if i==28:return tier(700,290,90)
    if i==36:return tier(120,54,24)
    if i==47:return tier(1550,530,120) if k==0 else tier(835,350,90)
    if i==2136: return tier(4100,1400,450)
    if i==50:return tier(8200,3620,1600) if k==0 else tier(245,90,0)
    if i==26:return tier(1270,440,140)
    if i in WHEELS:
        return tier(2380,870,265) if k else 0 # remesh the CAD tire by revolution
    if i in (1971,1974,1998,2003):return 0 # duplicate skin, or internal core
    if 'AER' in p.assy:
        if 'composite' in n or 'nomex' in n:
            return tier(370,160,55)
        if i==2005:return tier(600,220,80)
        if i in (2043,1947):return tier(135,35,0)
        if v<80 and p.L<.15:return 0
        return tier(72,30 if p.L>.13 else 0,12 if p.L>.20 else 0)
    if 'Unsprung' in p.assy:
        if 'rotor' in n:return tier(410,126,0)
        if 'upright)' in n:return tier(440,140,0)
        if 'hub)' in n:return tier(245,128,35)
        if 'centerlock' in n or 'rear hub nut' in n:return tier(150,42,0)
        if 'brembo' in n or i in (382,461): return tier(196,65,0)
        return tier(84 if v>70 else 0,0,0)
    if 'Suspension' in p.assy:
        if 'spring-' in n:return tier(635,220,0)
        if 'control arms' in p.line and (p.L>.125 or v>300) and k==0:
            return tier(255 if 'apex' in n else 124,105 if 'apex' in n else 46,44 if 'apex' in n else 18)
        if 'body-' in n or 'piston-' in n:return tier(170,50,16 if v>100 else 0) if v>30 else 0
        if 'bellcrank' in n:return tier(175,60,0) if v>45 else 0
    if 'Battery' in p.assy:
        if i==738 and k==1:return 0
        return tier(330,126,54) if i in (738,741,748) else tier(80,0,0)
    if 'Drivetrain' in p.assy or 'Thermals' in p.assy:
        if p.i==1765 and p.k>0:return 0
        if v<130 and p.L<.23:return 0
        if 'shaft' in n and p.L>.30:return tier(120,48,20)
        if 'emrax' in n:return tier(510,145,64)
        if 'rotor' in n:return tier(320,130,0)
        if p.L<.1 and v<350:return 0
        if v<67:return 0
        return tier(270 if v>770 else 95,68 if v>200 else 0,20 if v>1200 else 0)
    if i in (12,14,550,552):return tier(155,64,12)
    if i==416:return tier(260,60,0)
    if v<tier(100,240,1500):return 0
    return tier(140 if v>800 else 66,28 if p.L>.085 else 0,0)


def compact(x,t):
    valid=np.isfinite(x).all(axis=1)
    tri=x[t]
    keep=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-11
    t=t[keep&valid[t].all(axis=1)]
    if not len(t):return x[:0],t
    j,t=np.unique(t.flatten(),return_inverse=True)
    return x[j],t.reshape(-1,3).astype(np.int32)


def prepare(p):
    x,t,ns=p.geo()
    # Rejoin CAD facet seams. The 10 um grid is much smaller than the thinnest skins.
    _,a,r=np.unique(np.round(x*100000).astype('i4'),axis=0,return_index=True,return_inverse=True)
    return compact(x[a],r.ravel()[t])


class Simplifier:
    def __init__(self):
        module=Path(os.getenv('OR_MESH',TMP/'mesh'))/'node_modules/meshoptimizer/meshopt_simplifier.js'
        assert module.exists(), 'Install meshoptimizer 1.3.0 in the scratch directory first'
        self.proc=subprocess.Popen(['node',str(HERE/'simplify.mjs'),str(module)],
                         stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def __call__(self,x,t,count,sloppy=False):
        if count>=len(t):return x,t
        if count<=0:return x[:0],t[:0]
        i=self.proc.stdin;o=self.proc.stdout
        i.write(struct.pack('<4I',len(x),len(t),count,int(sloppy)))
        i.write(x.astype('<f4').tobytes())
        i.write(t.astype('<u4').tobytes())
        i.flush()
        n=struct.unpack('<I',o.read(4))[0]
        u=np.frombuffer(o.read(n*12),dtype='<i4').reshape(-1,3)
        return compact(x,u)
    def close(self):
        self.proc.stdin.write(bytes(16));self.proc.stdin.close()
        assert self.proc.wait(timeout=10)==0


def smooth(x,t,angle=55):
    """Split corners at creases. Angle weights handle long thin CAD triangles."""
    f=x[t];edges=np.roll(f,-1,axis=1)-f
    normals=unit(np.cross(edges[:,0],edges[:,1]))
    a=unit(edges);b=np.roll(-a,1,axis=1)
    angles=np.arccos(np.clip((a*b).sum(2),-1,1))
    ns=np.repeat(normals,3,axis=0);vert=t.ravel()
    order=np.argsort(vert,kind='stable')
    v=vert[order];n=ns[order];weights=angles.ravel()[order]
    starts=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1]
    sizes=np.diff(np.r_[starts,len(v)])
    # Compare a corner with other incident normals, allowing a common hard edge.
    first=np.repeat(starts,sizes)
    out=np.zeros_like(n);limit=math.cos(math.radians(angle))
    for k in range(min(int(sizes.max()),38)):
        valid=first+k<np.repeat(starts+sizes,sizes)
        idx=first[valid]+k
        match=(n[valid]*n[idx]).sum(1)>limit
        out[valid]+=n[idx]*(weights[idx]*match)[:,None]
    out=np.where((np.linalg.norm(out,axis=1)<1.e-6)[:,None],n,unit(out))
    corner=np.empty_like(out);corner[order]=out
    # Grading within 0.001 in the unit normal does not warrant an extra vertex.
    _,ids,ix=np.unique(np.c_[vert,(corner*1000).round().astype('i4')],axis=0,return_index=True,return_inverse=True)
    return x[vert[ids]],ix.reshape(-1,3).astype('i4'),corner[ids]


def export(parts,vis):
    by_level=[{} for _ in range(3)]
    decimate=Simplifier()
    stats=[]
    for p in parts:
        budgets=[min(p.n,target(p,vis,j)) for j in range(3)]
        if not max(budgets):continue
        x,t=prepare(p)
        counts=[]
        for j,b in enumerate(budgets):
            if not b:counts.append(0);continue
            y,u=decimate(x,t,b,sloppy=p.i not in (2136,50,2010,2087,2081))
            if not len(u):counts.append(0);continue
            y,u,n=smooth(y,u,angle=50 if j==0 else 61)
            key=p.key.replace(':','_')
            by_level[j][key+'_v']=y.astype('f4')
            by_level[j][key+'_t']=u
            by_level[j][key+'_n']=n.astype('f4')
            counts.append(len(u))
        stats.append([p.key,p.name,p.assy,p.n,*vis[p.key][:2],*budgets,*counts])
    decimate.close()
    for j,d in enumerate(by_level):
        np.savez(TMP/f'lod{j}.npz',**d)
        print(j,sum(len(x) for k,x in d.items() if k.endswith('_t')), 'triangles')
    with (TMP/'reduction.csv').open('w',encoding='utf-8',newline='') as f:
        c=csv.writer(f);c.writerow(['key','name','assembly','original','external_px','cockpit_px','target0','target1','target2','lod0','lod1','lod2']);c.writerows(stats)
    print('Largest overruns',sorted([(r[9]-r[6],r[0]) for r in stats],reverse=True)[:7])

if __name__=='__main__':
    parts=load_all()
    vf=TMP/'vis.json'
    if not vf.exists():vf.write_text(json.dumps(visibility(parts)))
    export(parts,json.loads(vf.read_text()))
