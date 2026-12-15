"""Rebuild from the source GLBs and raw audio into fresh scratch. Never install."""
from pathlib import Path
import json,os,sys,subprocess,tempfile
from cad import HERE,TMP,BASE
from source_audio import CLIP,UTA

def fresh():
    path=Path(tempfile.mkdtemp(prefix='rebuild-',dir=TMP))
    modules=Path(os.getenv('OR_MESH',TMP/'mesh'))
    env=dict(os.environ,OR_TMP=str(path),OR_MESH=str(modules),OR_CLIP=str(CLIP),OR_UTA=str(UTA),
             PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    print('Rebuilding in',path,flush=True)
    subprocess.run([sys.executable,'-u',str(HERE/'rebuild.py'),'--worker'],env=env,check=True,cwd=HERE)
    a=json.loads((path/'delivery/manifest.json').read_text())
    ref=HERE/'out/manifest.json'
    if ref.exists():
        m=json.loads(ref.read_text())
        changed=[k for k in sorted(set(m['files'])|set(a['files'])) if m['files'].get(k)!=a['files'].get(k)]
        print('File differences',changed)
        assert not changed and m['zip_sha256']==a['zip_sha256']
        print('Matched all release hashes, including the complete archive.')
    print('Verified archive',a['zip_sha256'])


def worker():
    assert TMP.name.startswith('rebuild-') and not list(TMP.iterdir())
    from provenance import verify
    from reduce_mesh import export
    from cad import load_all,visibility
    from details import build
    import source_audio,orders,samples,monitor,stage,release
    from common import dump
    module=Path(os.environ['OR_MESH'])/'node_modules/meshoptimizer'
    assert json.loads((module/'package.json').read_text())['version']=='1.3.0'
    release.verify_base()
    parts=load_all()
    print('Computing source visibility for',len(parts),'primitives',flush=True)
    vis=visibility(parts)
    dump(TMP/'vis.json',vis)
    export(parts,vis)
    dump(TMP/'geometry.json',build(TMP/'geometry'))
    verify(TMP/'reports')
    source_audio.extract()
    source_audio.extract(UTA,source_audio.UTA_DIGEST,TMP/'uta')
    orders.analyze()
    orders.analyze(TMP/'uta')
    samples.generate()
    monitor.test()
    print('Building release',flush=True)
    stage.stage(TMP/'car')
    release.build(TMP/'car',TMP/'delivery')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Do not disable validation with Python -O')
    if '--worker' in sys.argv:worker()
    else:fresh()
