"""Read the positions of course markers for the driver, from the installed track only."""
from pathlib import Path
import os,struct,hashlib,collections,re
import numpy as np
TRACK='fsae_michigan18'
DIGEST='2cf0d2156b245a9d8d238fb4802f8cde68a1582c10e7be9c85cf9e147f366530'
HERE=Path(__file__).resolve().parent
PROJ=HERE.parent
TEMP=Path(os.environ.get('AM_TMP',PROJ.parent/'tmp/orion-ac-20261215/michigan'))
MEDIA=PROJ/'media/michigan'
REPORTS=PROJ/'reports/michigan'
for d in [TEMP,MEDIA,REPORTS]:d.mkdir(parents=True,exist_ok=True)

def source():
    p=Path(os.environ['BB_AC'])/'content/tracks'/TRACK/(TRACK+'.kn5')
    with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==DIGEST
    return p

def visit(fn):
    with source().open('rb') as f:
        def num():return struct.unpack('<I',f.read(4))[0]
        def name():return f.read(num()).decode('utf8','replace')
        assert f.read(6)==b'sc6969' and num()==6 and num()==0
        for i in range(num()):num();name();f.seek(num(),1)
        mats=[]
        for i in range(num()):
            mat=name();shader=name();f.seek(6,1)
            for j in range(num()):name();f.seek(40,1)
            param={}
            for j in range(num()):u=name();num();param[u]=name()
            mats.append((mat,param.get('txDiffuse','')))
        def item(parent,m):
            kind=num();k=name();children=num();enabled=f.read(1)
            if kind==1:
                base=np.frombuffer(f.read(64),'<f4').reshape(4,4)@m
                fn(parent,k,base,None,None,None)
                for _ in range(children):item(parent+[k],base)
            else:
                assert kind==2 and not children,(kind,k,children)
                flags=f.read(3);n=num()
                v=np.frombuffer(f.read(44*n),'<f4').reshape(-1,11)[:,:3]
                idx=np.frombuffer(f.read(2*num()),'<u2').reshape(-1,3)
                mat=mats[num()]
                f.seek(29,1)
                fn(parent,k,m,v@m[:3,:3]+m[3,:3],idx,mat)
        item([],np.eye(4))
        assert not f.read(1)

def inventory():
    nodes=[];mats=collections.defaultdict(list)
    def info(parent,name,m,x,t,mat):
        if x is None:
            nodes.append(name)
            if 'AC_' in name:print(name,m[3,:3].round(2),m[2,:3].round(3))
        elif len(x):mats[mat].append((name,len(x),x.min(0),x.max(0)))
    visit(info)
    print('Nodes',len(nodes),collections.Counter(re.sub('[0-9]+','#',n)for n in nodes).most_common(18))
    for k,a in mats.items():
        print(k,len(a),sum(r[1] for r in a),a[0][0],np.round(np.min([r[2]for r in a],axis=0),2),np.round(np.max([r[3]for r in a],axis=0),2))
ORI=np.array([-88.29515839,194.36862183])
ROT=np.array([[np.sin(.25),np.cos(.25)],[-np.cos(.25),np.sin(.25)]])
def local(x):return (x-ORI)@ROT
def world(x):return x@ROT.T+ORI

def markers():
    nodes={};extent={}
    def collect(parent,name,m,x,t,mat):
        if x is None and name.startswith('AC_'):nodes[name]=m
        if x is not None and name.startswith('AC_POBJECT_'):
            extent[int(name.rsplit('_',1)[1])]=np.ptp(x,axis=0)
    visit(collect)
    xyz=np.array([nodes['AC_POBJECT_'+str(i)][3,:3] for i in range(494)])
    cones=local(xyz[:,[0,2]])
    gates={k:local(np.array([nodes['AC_'+k+'_'+d][3,[0,2]]for d in ['L','R']])) for k in ('AB_START','AB_FINISH','TIME_1','TIME_2')}
    return cones,np.array([extent[i]for i in range(len(cones))]),gates

def diagram(route=None,driven=None,numbered=True,name='study.png'):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    p,d,gate=markers()
    fig,ax=plt.subplots(3,1,figsize=(18,13.5),constrained_layout=True)
    for a,(lo,hi) in zip(ax,[(-3,205),(185,398),(375,580)]):
        a.scatter(p[:,0],p[:,1],color=np.where(d[:,1]>.35,'#3067cc','#df6512'),s=11)
        if numbered:
            for i,(s,z) in enumerate(p):
                if lo<s<hi:a.text(s,z-.37,str(i),va='bottom',ha='center',size=7,clip_on=True)
        for k,v in gate.items():a.plot(v[:,0],v[:,1],c='#0f7d70',lw=1)
        if route is not None:a.plot(*route.T,c='#4282cc',lw=1.4)
        if driven is not None:a.plot(*driven.T,c='#ac2946',lw=1)
        a.set(xlim=(lo,hi),ylim=(40,-25),aspect='equal')
        a.set_xticks(np.arange(np.ceil(lo/10)*10,hi,10));a.set_yticks(np.arange(-20,41,5))
        a.grid(alpha=.22);a.tick_params(labelsize=8)
    fig.savefig(TEMP/name,dpi=105);plt.close(fig)

if __name__=='__main__':diagram()
