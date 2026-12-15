"""Summarize paired AC benchmarking with an audit trail of per-frame intervals."""
import csv,io,json,sys,hashlib,statistics as st,zipfile,shutil,os
from collections import defaultdict
from pathlib import Path
import numpy as np
from stage import TMP,HERE,SOURCE,PAD,ORIGINAL,APPNAME,files,ini_read,app_for,verify_physics,sha,ID,put
from release import OUT,CAR_REL,APP_REL,REPORTS
from common import dump

RUN_ORDER={'wheelmove':'baab','wheel1440':'abba','wheel2':'abccba','wheel4':'bcaacb','wheel8':'ab'}
VARIANTS={'a':'base','b':'native02','c':'compact02'}
LABELS=dict(base='Original',native02='Installed',compact02='Light trial')


def read(path):return json.loads(path.read_text(encoding='utf8'))

def collect():
    data=[]
    source=OUT/'assettocorsa'
    expected={'base':files(ORIGINAL),'native02':files(source/CAR_REL),'compact02':files(TMP/'compact02')}
    audio=files(source/APP_REL)
    assert all(verify_physics(f) for f in (TMP/'compact02',source/CAR_REL))
    trace=REPORTS/'frames.zip'
    cfg={}
    identities={}
    with zipfile.ZipFile(trace,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as archive:
        for prefix,types in RUN_ORDER.items():
            for n,slot in enumerate(types,1):
                name=VARIANTS[slot]
                cr=TMP/'runs'/f'{prefix}-{n}-{name}'
                identity=read(cr/'identity.json')
                assert identity['profile']=='matched' and identity['variant']==name
                assert identity['car']==expected[name] and identity['audio']==(audio if name!='base' else {})
                done=read(cr/'complete.json')
                assert done['app_removed'] and done['restored']
                log=(cr/'custom_shaders_patch.log').read_text(encoding='utf8',errors='replace')
                if name!='base':
                    assert log.count('Benjamin27 Orion sample ')==7 and log.count(' valid=true')>=7
                ini=ini_read(cr/'test_video.ini')
                w,h,aa=[int(ini['VIDEO'][i])for i in ('WIDTH','HEIGHT','AASAMPLES')]
                assert ini['CAMERA']['MODE']=='DEFAULT' and ini['VIDEO']['VSYNC']=='0'
                assert ini['VIDEO']['FULLSCREEN']=='0'
                assert f'WM_SIZE {w} {h}' in (cr/'log.txt').read_text(encoding='utf8',errors='replace')
                ck=f'{w}x{h}-{aa}x'
                assert cfg.setdefault(ck,ini)==ini
                if not (REPORTS/'settings').exists():(REPORTS/'settings').mkdir()
                shutil.copy2(cr/'test_video.ini',REPORTS/'settings'/(ck+'.ini'))
                identities[name]=dict(kn5=identity['car'][ID+'.kn5'],script=identity['car']['data/script.lua'],app=identity['audio'])
                am=cr/'acs_memory.json'
                acmem=read(am) if am.is_file() else {}
                timings=read(cr/'timings.json')
                for tag,r in timings.items():
                    has_speed=tag=='moving'
                    assert (identity['track']==PAD)==has_speed
                    gpu=read(cr/(('sweep' if has_speed else tag)+'_gpu.json'))
                    before=read(cr/'before.json')
                    seconds=r['wall']
                    tracepath=cr/(tag+'.csv')
                    frame=np.loadtxt(tracepath,skiprows=1,delimiter=',')
                    assert np.all(np.diff(frame[:,0])==1)
                    assert np.all(frame[:,3]==(0 if tag=='threequarter' else 1))
                    dt=frame[:,1]*1000
                    assert np.isclose(r['dt_mean'],dt.mean()) and len(dt)==r['n']
                    assert abs(dt.sum()/1000-seconds)<.2
                    if has_speed:
                        assert frame[:,4].max()>138 and frame[:,5].max()>6100 and frame[-1,4]<1
                        assert frame[0,4]<.35 and abs(seconds-11.4)<.3
                    else:assert np.abs(frame[:,4]).max()<.3 and abs(seconds-9.)<.10
                    archive.write(tracepath,cr.name+'/'+tracepath.name)
                    row=dict(run=cr.name,model=LABELS[name],track=identity['track'],view=tag,width=w,height=h,MSAA=aa,
                        frames=len(dt),time_s=round(seconds,4),fps=round(len(dt)/seconds,2),
                        mean_ms=round(float(dt.mean()),5),p50_ms=round(float(np.median(dt)),5),
                        p95_ms=round(float(np.percentile(dt,95)),5),p99_ms=round(float(np.percentile(dt,99)),5),
                        max_ms=round(float(dt.max()),5),over_11ms111=int((dt>1000/90).sum()),
                        max_kmh=round(float(frame[:,4].max()),2),gpu=gpu['name'],vram_total_mib=int(gpu['memory.total']),
                        vram_before_mib=int(before['memory.used']),vram_sample_mib=int(gpu['memory.used']),
                        watts_at_sample=float(gpu['power.draw']),gpu_pct_at_sample=int(gpu['utilization.gpu']),
                        trace_sha256=sha(tracepath),config_sha256=sha(cr/'test_video.ini'))
                    for k,v in [('ac_dedicated_mib','DedicatedUsage'),('ac_shared_mib','SharedUsage'),('ac_committed_mib','TotalCommitted')]:
                        row[k]=round(acmem[v]/1048576,2) if acmem else ''
                    data.append(row)
    dump(REPORTS/'benchmark_builds.json',identities)
    with (REPORTS/'timing_runs.csv').open('w',encoding='utf8',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]))
        w.writeheader();w.writerows(data)
    return data

def aggregate(data):
    groups=defaultdict(list)
    for row in data:groups[(row['height'],row['MSAA'],row['view'],row['model'])].append(row)
    rows=[]
    for (height,aa,tag,name),runs in sorted(groups.items()):
        def v(k):return [m[k] for m in runs]
        rows.append(dict(height=height,MSAA=aa,view=tag,model=name,n_runs=len(runs),
            mean_ms=round(st.mean(v('mean_ms')),4),min_run_ms=min(v('mean_ms')),max_run_ms=max(v('mean_ms')),
            worst_p99_ms=max(v('p99_ms')),n_frames=sum(v('frames')),n_over=sum(v('over_11ms111')),
            mean_start_vram_mib=round(st.mean(v('vram_before_mib')))))
    with (REPORTS/'timing_summary.csv').open('w',encoding='utf8',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
    for r in rows:
        if r['view']!='threequarter':
            print(r['height'],r['MSAA'],r['view'],r['model'],r['n_runs'],r['mean_ms'],r['worst_p99_ms'],r['n_over'],r['n_frames'])
    return rows

if __name__=='__main__':aggregate(collect())
