"""Prove the reduced build came from the posted exports. Check two acoustic hypotheses."""
from cad import HERE,TMP,CAD,ADDS,FILES,GLB
from common import dump,sha
import hashlib,zipfile,csv,shutil
import numpy as np

THREAD='team CAD export'
ASSETS={
 'main': (CAD/'Orion_BeamNG_export.zip',404205049,
          'team CAD export'),
 'additional': (ADDS/'Orion_dash_light_steering_GLBs.zip',49239371,
                'team CAD export')}

def sprockets(g):
    # Identify cyclic symmetry in the outside half millimetre of the tooth envelope.
    # Try a range of counts and verify it independently at two larger depths.
    teeth={}
    for part in g.parts:
        if part.i not in (1694,1778):continue
        x=part.positions()[:,[0,2]]
        x-=(x.max(0)+x.min(0))*.5
        r=np.linalg.norm(x,axis=1)
        a=np.arctan2(x[:,1],x[:,0])
        test=np.arange(5,81)
        depths=[]
        for d in [.0005,.0015,.0025]:
            ang=a[r>=r.max()-d]
            score=abs(np.exp(1j*ang[:,None]*test).mean(0))
            strongest=int(test[score.argmax()])
            depths.append(dict(depth_mm=d*1e3,vertices=len(ang),count=strongest,coherence=float(score.max())))
            assert strongest==(13 if part.i==1778 else 43)
        teeth[part.name]=depths
    assert len(teeth)==2
    return teeth

def verify(folder=None):
    result=dict(thread=THREAD,archives={},glb={})
    for role,(z,size,link) in ASSETS.items():
        assert z.stat().st_size==size
        with z.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        result['archives'][role]=dict(slack=link,name=z.name,bytes=size,sha256=digest)
        with zipfile.ZipFile(z) as archive:
            for key,(p,expected) in FILES.items():
                if (role=='main')!=(key=='main'):continue
                member='Orion_BeamNG.glb' if key=='main' else p.name
                with archive.open(member) as f:
                    assert hashlib.file_digest(f,'sha256').hexdigest()==expected
                g=GLB(key,verify=True)
                result['glb'][key]=dict(archive_member=member,local_name=p.name,sha256=expected,
                    bytes=p.stat().st_size,primitives=len(g.parts),instanced_triangles=sum(p.n for p in g.parts))
                if key=='main':
                    result['sprockets']=sprockets(g)
                    assert result['glb'][key]['instanced_triangles']==22902156
                del g
    if folder:
        folder.mkdir(exist_ok=True,parents=True)
        dump(folder/'geometry_sources.json',result)
        with (CAD/'active_parts_without_glb_geometry.csv').open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        assert len(rows)==75
        # Strip absolute source paths. Keep the exporter's component identities and notes.
        with (folder/'orion_missing_geometry.csv').open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=[k for k in rows[0] if k!='source_file'],extrasaction='ignore')
            w.writeheader();w.writerows(rows)
        shutil.copyfile(TMP/'reduction.csv',folder/'reduction.csv')
    return result

if __name__=='__main__':print(verify(HERE/'reports')['glb'])
