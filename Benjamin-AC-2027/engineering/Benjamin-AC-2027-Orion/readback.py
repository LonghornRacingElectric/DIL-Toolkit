"""Independent structural check for the rigid KN5 v5 files produced here."""
from pathlib import Path
import hashlib,struct,io
import numpy as np

def check(path,return_meshes=False):
    raw=path.read_bytes()
    f=io.BytesIO(raw)
    def get(fmt):
        return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))
    def num():
        n=get('i')[0];assert n>=0;return n
    def name():return f.read(num()).decode()
    assert f.read(6)==b'sc6969' and num()==5
    textures={};mips={};total=0
    for _ in range(num()):
        assert num()==1
        k=name();b=f.read(num());assert b[:4]==b'DDS '
        h,w=struct.unpack_from('<II',b,12)
        m=struct.unpack_from('<I',b,28)[0] or 1
        total+=len(b);textures[k]=b
        if b[84:88]==b'DXT1':
            assert len(b)==128+sum(8*max(1,(h>>i)//4)*max(1,(w>>i)//4)for i in range(m))
            assert struct.unpack_from('<I',b,20)[0]==h*w//2
        else:
            assert len(b)==128+sum(4*max(1,h>>i)*max(1,w>>i) for i in range(m))
        mips[k]=(w,h,m)
    mats={};shaders={}
    for _ in range(num()):
        k=name();shader=name();f.read(6)
        assert k not in mats
        for __ in range(num()):name();f.read(40)
        resources={}
        for slot in range(num()):
            uniform=name();assert num()==slot
            tex=name();assert tex in textures and uniform not in resources
            resources[uniform]=tex
        mats[k]=resources.get('txDiffuse')
        shaders[k]=dict(shader=shader,resources=resources)
    nodes=set();mesh={};lo=np.full(3,100.);hi=-lo
    def walk(parent,mat):
        cl=num();k=name();nc=num()
        assert k not in nodes and k not in mesh,k
        assert f.read(1)==b'\x01'
        if cl==1:
            nodes.add(k)
            x=np.frombuffer(f.read(64),dtype='<f4').reshape(4,4)@mat
            assert np.isfinite(x).all()
            for _ in range(nc):walk(parent+[k],x)
        else:
            assert cl==2 and nc==0
            shadow,visible,trans=get('???')
            n=num();assert 0<n<=65535
            v=np.frombuffer(f.read(n*44),dtype='<f4').reshape(-1,11)
            assert np.isfinite(v).all()
            assert np.allclose(np.linalg.norm(v[:,3:6],axis=1),1,atol=.002)
            m=num();assert m>0 and m%3==0
            t=np.frombuffer(f.read(m*2),dtype='<u2').reshape(-1,3)
            assert t.max()<n
            material=list(mats)[num()]
            assert num()==0
            l1,l2,x0,x1,x2,r,render=get('6f?')
            assert r>0 and np.isfinite(r)
            assert np.linalg.norm(v[:,:3]-[x0,x1,x2],axis=1).max()<=r+.00001
            world=v[:,:3]@mat[:3,:3]+mat[3,:3]
            lo[:]=np.minimum(lo,world.min(0));hi[:]=np.maximum(hi,world.max(0))
            flags=dict(pilot='B27_PILOT' in parent,low='COCKPIT_LR' in parent,high='COCKPIT_HR' in parent)
            mesh[k]=dict(vertices=n,triangles=m//3,material=material,**flags)
            if return_meshes:
                mesh[k].update(mat=material,x=world,t=t.copy(),normal=v[:,3:6]@mat[:3,:3],uv=v[:,6:8])
    walk([],np.eye(4))
    assert f.tell()==len(raw)
    if return_meshes:return mesh,mats,textures
    counts={}
    for label,active in [('all',lambda x:True),('driver',lambda x:not x['pilot'] and not x['low']),
                         ('externalHR',lambda x:not x['low']),('externalLR',lambda x:not x['high'])]:
        s=[x for x in mesh.values() if active(x)]
        counts[label]=dict(meshes=len(s),vertices=sum(x['vertices']for x in s),triangles=sum(x['triangles']for x in s))
    return dict(file=path.name,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
                textures=total,mipchains=mips,materials=len(mats),shaders=shaders,bounds_m=np.round([lo,hi],6).tolist(),
                geometry=counts,nodes=sorted(nodes),meshes=mesh)


if __name__=='__main__':
    from cad import BASE,TMP
    from common import ID
    for p in [BASE/'out/assettocorsa/content/cars'/ID/(ID+'.kn5'),*sorted((TMP/'geometry').glob('*.kn5'))]:
        r=check(p)
        print(p.name, r['geometry']['all'],r['geometry']['driver'],r['bounds_m'])
