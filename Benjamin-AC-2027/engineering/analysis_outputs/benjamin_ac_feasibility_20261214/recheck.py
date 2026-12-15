"""Compare all numerical products between two independent run directories.
Call after both directories have a baseline.json. Chart and timing labels can
vary between runs, so compare the underlying data instead.
"""
from pathlib import Path
import sys,json
from bench import DIR,sha,save_json

def main(target):
    t=Path(target).resolve()
    assert t!=DIR and t.is_dir()
    checks={}
    for sub in ['reference','results']:
        for f in sorted((DIR/sub).iterdir()):
            if f.name in {'timings.csv','bench.json','verification.json'} or not f.is_file():continue
            rel=f.relative_to(DIR)
            checks[rel.as_posix()]=sha(f)
            assert sha(t/rel)==checks[rel.as_posix()],rel
    runs=[]
    for location in [DIR,t]:
        bench=json.loads((location/'results/bench.json').read_text())
        timings=bench.pop('batch_times_us')
        runs.append((bench,{r['mode']:r['median'] for r in timings if r['relaxation']}))
    assert runs[0][0]==runs[1][0]
    assert len(checks)>=27
    save_json('verification',dict(deterministic_files=len(checks),sha256=checks,
       benchmark_excluding_timing_identical=True,median_four_wheels_with_relaxation_us=[x[1] for x in runs],
       note='Two fresh force exports, Lua checks, shape tests and full 195-case Docker solutions. Timings vary. No AC game calls.'))
    print(len(checks),'files identical. Numerical benchmark checks identical.')
if __name__=='__main__':main(sys.argv[1])
