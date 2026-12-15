"""Reader for the native SolidWorks GLB exports in the LHRe Orion thread."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os,sys,mmap,csv,json,struct,hashlib,math
import numpy as np
from scipy.spatial.transform import Rotation

HERE=Path(__file__).resolve().parent
WS=HERE.parent
BASE=Path(os.getenv('BB_WK',WS/'Benjamin-AC-2027'))
TMP=Path(os.getenv('OR_TMP',WS/'tmp/orion-ac-20261215'))
CAD=Path(os.getenv('OR_CAD',WS/'computa_outputs/orion_beamng_20261209'))
ADDS=CAD.parent/'orion_dash_20261210'
sys.path.insert(0,str(BASE/'tools'))
TMP.mkdir(exist_ok=True,parents=True)
FILES={
 'main':(CAD/'Orion_BeamNG_partial.glb','0787addb4c03735b7be2fe0a0f8731914f8e43f9121393392d1793bb9be68857'),
 'rim':(ADDS/'25-BDY-1300-00 (Steering Wheel Assembly).glb','2a18fad250bde0f3b07428f715f8a7140173da329df2b56ebb910724666b7600'),
 'dash':(ADDS/'25-BDY-1700-R3 (Dash Assembly).glb','5e3198a27b3343f330e36899dfa03cfe22a98874f3a6c5869a0458c99d5d57a2'),
}
# Source axes: forward, left, up. AC axes: left, up, forward.
def unit(x):
    return x/np.maximum(1.e-14,np.linalg.norm(x,axis=-1,keepdims=True))


class GLB:
    def __init__(self,name,verify=True):
        self.label=name
        self.path,wanted=FILES[name]
        with self.path.open('rb') as f:
            if verify:
                assert hashlib.file_digest(f,'sha256').hexdigest()==wanted, self.path
            self.b=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
        magic,ver,size,n,fmt=struct.unpack_from('<4sIII4s',self.b)
        assert (magic,ver,size,fmt)==(b'glTF',2,len(self.b),b'JSON')
        self.j=json.loads(self.b[20:20+n])
        self.off=28+n
        assert self.b[24+n:28+n]==b'BIN\0'
        self.parts=[]
        def visit(i,parent,tree):
            node=self.j['nodes'][i]
            mat=np.identity(4)
            if 'matrix' in node:
                mat=np.asarray(node['matrix']).reshape(4,4).T
            else:
                rot=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()
                mat[:3,:3]=rot@np.diag(node.get('scale',[1,1,1]))
                mat[:3,3]=node.get('translation',[0,0,0])
            mat=parent@mat
            tree=tree+[node['name']]
            if 'mesh' in node:
                for k,prim in enumerate(self.j['meshes'][node['mesh']]['primitives']):
                    if 'POSITION' in prim['attributes']:
                        self.parts.append(Part(self,i,k,tree,mat,prim))
            for c in node.get('children',[]):visit(c,mat,tree)
        for i in self.j['scenes'][self.j.get('scene',0)]['nodes']:visit(i,np.eye(4),[])
    def read(self,i):
        a=self.j['accessors'][i];v=self.j['bufferViews'][a['bufferView']]
        dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']])
        offset=self.off+v.get('byteOffset',0)+a.get('byteOffset',0)
        return np.ndarray((a['count'],dim),dt,self.b,offset,(v.get('byteStride',dt.itemsize*dim),dt.itemsize))


@dataclass
class Part:
    glb: GLB
    i: int
    k: int
    tree: list
    matrix: np.ndarray
    prim: dict
    def __post_init__(self):
        self.src=self.glb.label
        self.key=f'{self.src}:{self.i}:{self.k}'
        self.name=self.tree[-1].split('/')[-1]
        self.line='|'.join(self.tree).lower()
        self.assy=self.tree[2] if self.src=='main' else self.src
        self.rgb=np.array(self.glb.j['materials'][self.prim['material']].get('pbrMetallicRoughness',{}).get('baseColorFactor',[1.,1.,1.,1.])[:3])
        idx=self.prim.get('indices',self.prim['attributes']['POSITION'])
        self.n=self.glb.j['accessors'][idx]['count']//3
        a=self.glb.j['accessors'][self.prim['attributes']['POSITION']]
        if 'min' in a:
            from itertools import product
            xyz=np.array(list(product(*zip(a['min'],a['max']))))
            p=xyz@self.matrix[:3,:3].T + self.matrix[:3,3]
        else:
            p=self.positions()
        self.lo=p.min(0); self.hi=p.max(0)
        self.size=self.hi-self.lo; self.center=(self.lo+self.hi)/2
        self.L=float(np.max(self.size))
    def positions(self):
        return self.glb.read(self.prim['attributes']['POSITION'])@self.matrix[:3,:3].T + self.matrix[:3,3]
    def indices(self):
        if 'indices' in self.prim:return self.glb.read(self.prim['indices']).reshape(-1,3).astype(np.int32)
        return np.arange(3*self.n,dtype=np.int32).reshape(-1,3)
    def geo(self):
        p=self.positions()
        t=self.indices()
        norm=unit(self.glb.read(self.prim['attributes']['NORMAL'])@np.linalg.inv(self.matrix[:3,:3]))
        g=p[t]
        vec=np.cross(g[:,1]-g[:,0],g[:,2]-g[:,0])
        bad=(vec*norm[t].sum(1)).sum(1)<0
        t[bad]=t[bad,::-1]
        return p,t,norm


def load_all(verify=True):
    return [p for src in FILES for p in GLB(src,verify).parts]


def candidate(p):
    i,k,L=p.i,p.k,p.L
    if p.src=='rim':return True
    if p.src=='dash':return L>=.010 and (i<30 or i>870)
    if 28<=i<=48:return i in (28,36,47)  # replace the rigid arms with articulated sleeves
    if 54<=i<=112:return False # coarse board and lenses built from the light extents
    if 'Battery Assembly' in p.assy:return i in {738,741,746,748,749,751}
    if 'Pedal Box' in p.assy:return L>.135
    if 'Thermals' in p.assy:
        return i!=1830 and L>.10  # radiator becomes a textured box
    if 'Drivetrain' in p.assy:
        return L>.085 and i!=1787 and not any(s in p.name.lower() for s in ['washer','bolt','chain link'])
    if 'AER' in p.assy:
        return L>.065 and 'rib' not in p.name.lower() and 'core' not in p.name.lower() and 'spar' not in p.name.lower()
    if 'Unsprung' in p.assy:return L>.062 and 'pin)' not in p.name.lower()
    if 'Steering' in p.assy:return L>.057 or i in (435,438)
    if 'Suspension' in p.assy:return L>.055
    return L>.043 or i in (550,551,552)


def visibility(parts):
    """Per-primitive coverage from twenty exterior directions plus a cockpit fan.
    All triangles in a retained component remain eligible, including reverse faces."""
    import moderngl as mgl
    ctx=mgl.create_standalone_context()
    shader=ctx.program(vertex_shader="""#version 330
    in vec3 pos;
    uniform mat4 clip;
    uniform float num;
    flat out float id;
    void main(){ gl_Position=clip*vec4(pos,1.0); id=num; }""",
    fragment_shader="""#version 330
    flat in float id;
    out float val;
    void main(){val=id;}""")
    tex=ctx.texture((1280,960),1,dtype='f4')
    fbo=ctx.framebuffer([tex],ctx.depth_renderbuffer(tex.size))
    fbo.use();ctx.enable(mgl.DEPTH_TEST)
    draws=[]
    for j,p in enumerate(parts,1):
        if not candidate(p): continue
        v=ctx.buffer(p.positions().astype('f4').tobytes())
        i=ctx.buffer(p.indices().tobytes())
        vao=ctx.vertex_array(shader,[(v,'3f','pos')],i)
        draws.append((j,vao,v,i))
    views=[]
    for angle in (8,36):
        for az in np.arange(10)*np.pi/5:
            h=math.radians(angle)
            n=np.array([np.cos(az)*np.cos(h),np.sin(az)*np.cos(h),np.sin(h)])
            views.append(([-.48,0,.445]+n*6,-n,26))
    for az in [0,48,-48,115,-115]:
        v=math.radians(az)
        views.append(([-.817,0,.808],[np.cos(v),np.sin(v),-.44],75))
    counts=[]
    for eye,look,fov in views:
        z=unit(np.array(look));x=unit(np.cross(z,[0,0,1]));y=np.cross(x,z)
        mat=np.eye(4);mat[:3,:3]=np.array([x,y,z]);mat[:3,3]=-mat[:3,:3]@eye
        q=1/np.tan(np.deg2rad(fov/2));near=.04;far=12
        proj=np.array([[q*.75,0,0,0],[0,q,0,0],[0,0,(far+near)/(far-near),-2*far*near/(far-near)],[0,0,1,0]])
        shader['clip'].write((proj@mat).T.astype('f4').tobytes())
        fbo.clear()
        for j,vao,_,_ in draws:
            shader['num'].value=float(j);vao.render()
        ids=np.frombuffer(tex.read(),dtype='f4').astype('i4')
        counts.append(np.bincount(ids,minlength=len(parts)+1)[1:])
    a=np.array(counts)
    out={p.key:[int(a[:20,j].max()),int(a[20:,j].max()),int(a[:,j].sum())] for j,p in enumerate(parts)}
    for _,vao,v,i in draws:vao.release();v.release();i.release()
    ctx.release()
    return out


if __name__=='__main__':
    parts=load_all()
    print('Source primitives',len(parts),'triangles',sum(p.n for p in parts),flush=True)
    print('After filtering',sum(candidate(p) for p in parts),sum(p.n for p in parts if candidate(p)),flush=True)
    vis=visibility(parts)
    (TMP/'vis.json').write_text(json.dumps(vis))
    print('Visible',sum(max(v)>0 for v in vis.values()))
    with (TMP/'coverage.tsv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t')
        for p in parts:
            if candidate(p): w.writerow([p.key,p.name,*vis[p.key],p.n,*np.round(p.size*1000).astype(int)])
