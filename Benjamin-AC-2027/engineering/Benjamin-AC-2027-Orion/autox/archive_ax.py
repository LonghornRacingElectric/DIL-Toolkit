"""Retain only the relevant drive logs, control settings and timing evidence."""
from footage import *
import zipfile
from sweep import INPUTS

def archive():
    ids=['cab07','tail07b','beauty07','break01',*INPUTS]
    files=['drive.csv','pictures.csv','audio.csv','run.json','restored.json','options.json','settings.json']
    checks=json.loads((REPORTS/'verification.json').read_text(encoding='utf8'))
    filename='Michigan-AC-telemetry.zip'
    path=REPORTS/filename
    manifest={}
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for k in ids:
            for item in files:
                f=TEMP/k/item
                dest=k+'/'+item
                sha256=sha(f)
                assert checks['runs'][k]['hashes'].get(item,sha256)==sha256
                z.write(f,dest)
                manifest[dest]=sha256
        z.writestr('files.json',json.dumps(manifest,indent=2,sort_keys=True))
    with zipfile.ZipFile(path)as z:
        assert set(z.namelist())==set(manifest)|{'files.json'}
        for dst,h in manifest.items():
            with z.open(dst)as file:assert hashlib.file_digest(file,'sha256').hexdigest()==h
    stats=dict(name=filename,bytes=path.stat().st_size,sha256=sha(path),takes=ids,files=files)
    dump(REPORTS/'archive.json',stats)
    print(stats)
if __name__=='__main__':archive()
