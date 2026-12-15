"""Footprint comparison with medium exterior tessellation and full near controls."""
from stage import *
from details import Batch,load_all,tires,electronics,mirrors,cooling,pilot
from finishes import screen
from cad import np
from readback import check


def build(dest):
    # Keep the native hierarchy and front cockpit. Use the cheaper outer shell.
    parts=load_all(False)
    b=Batch(1)
    b.read_cad(parts)
    for key in list(b.by):
        if key[0] in ('COCKPIT_HR','STEER_HR'):del b.by[key]
    index={p.key.replace(':','_'):p for p in parts}
    with np.load(TMP/'lod0.npz') as mesh:
        for key in [k[:-2] for k in mesh.files if k.endswith('_v') and not k.startswith('main_')]:
            p=index[key]
            b.cockpit(p,mesh[key+'_v'].astype(float),mesh[key+'_t'],mesh[key+'_n'].astype(float),'HR')
    tires(b);electronics(b);mirrors(b);cooling(b);pilot(b)
    b.sc.images['dash.dds']=screen()
    b.finish()
    # Retain all mips but avoid redundant 32-bit atlas blocks in the reduced version.
    import kn5,finishes
    def compact_dds(im):
        if im.size==(256,128):
            im=im.resize((128,64),0)
        return finishes.ddsmip(im)
    kn5.image_bytes=compact_dds
    stage(dest)
    f=dest/(ID+'.kn5')
    b.sc.save(f)
    from tyre_shader import bind
    bind(f,1)
    med=dest/(ID+'_lod_b.kn5')
    assert med.resolve().parent==dest.resolve() and sha(med)==sha(TMP/'geometry'/med.name)
    med.unlink()
    ini(dest/'data/lods.ini',{
      'COCKPIT_HR':dict(DISTANCE_SWITCH=6),
      'DRIVER_HR':dict(DISTANCE_SWITCH=20),
      'LOD_0':dict(FILE=ID+'.kn5',IN=0,OUT=40),
      'LOD_1':dict(FILE=ID+'_lod_c.kn5',IN=40,OUT=2500)})
    verify_physics(dest)
    result=check(f)
    print('Compact',result['bytes'],result['geometry'])

if __name__=='__main__':build(TMP/sys.argv[1])
