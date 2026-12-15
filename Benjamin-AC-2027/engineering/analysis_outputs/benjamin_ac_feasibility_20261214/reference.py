"""Build dry, signed R20 reference data in the pinned BobSim container."""
import sys, os, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import qmc
sys.path[:0] = ['/workspace','/evaluator']
from _0_Utils.vehicle_io import parse_tir
from tire import MF52Tire

root = Path('/work')
out = root/'reference'
out.mkdir(exist_ok=True)
rf = Path('/rf')
v = json.loads((rf/'inputs/vehicle.json').read_text())
tir = next(k for k in v['source'] if k.endswith('.tir'))
source = Path('/workspace/_0_Utils/tire_templates')/tir
slip = Path('/workspace/_0_Utils/external/BobLib/BobLib/Chassis/Suspension/Tires/MF52/SlipModel/TransientSlip.mo')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
hashes = {p.name:sha(p) for p in [source,Path('/evaluator/tire.py'),Path('/workspace/2027.yml'),Path('/workspace/_0_Utils/vehicle_io.py'),slip]}
for k,h in hashes.items():
    assert (h == v['source'].get(k,'4071d26df6b8d5577c091f17728369ac0ec1ecd96a19e23a00210f353c8bac93')),k
assert sha(rf/'build.json')=='ca59b5e21b995cf104314bb6a4e5966fe17ab9139c0f5140ff51fd2b80dfa07a'
assert hashes[tir]=='9e854e0c68ffe8533ceb5b266a0166dddfa80ea07f81c5ac18eaa0eff1831e0e'
assert hashes['tire.py']=='f93070e109cfb6033c56e4ebf196c7f3a0b1059f782d1e960895b00a4c1453f0'
raw = parse_tir(source)
c = dict(raw)
assert v['scaled_fields']==['PDX1','PDX2','PDY1','PDY2'] and v['grip_scale']==.6225437130779028
for k in v['scaled_fields']:
    c[k] *= v['grip_scale']
tire = MF52Tire(c)
values = dict(tire.coefficients)
for k in 'CAMMIN CAMMAX PTX1 PTX2 PTX3 PTY1 PTY2 LSGKP LSGAL VERTICAL_STIFFNESS IP'.split():
    values[k]=float(c[k])
(out/'road_parameters.json').write_text(json.dumps(values,indent=2,sort_keys=True,allow_nan=False)+'\n')
cols = 'Fz_N alpha_rad kappa gamma_rad v_mps Fx_N Fy_N Mx_Nm My_Nm Mz_Nm'.split()
def evaluate(paths):
    return np.column_stack([paths,*tire.evaluate(*paths.T)])

checks={}
for kind in ('road','fit'):
    src=rf/f'inputs/{kind}.csv'
    d=pd.read_csv(src)
    arg = np.array([d.load_N, np.deg2rad(d.alpha_deg), d.kappa,np.deg2rad(d.gamma_deg), np.full(len(d),10.)]).T
    gap=np.max(np.abs(evaluate(arg)[:,5:]-d[cols[5:]].to_numpy()))
    assert gap < 1e-7, gap
    checks[kind]={'n':len(d), 'max_si':float(gap),'sha256':sha(src)}

lo=[c['FZMIN'],c['ALPMIN'],c['KPUMIN'],c['CAMMIN'],3.]
hi=[c['FZMAX'],c['ALPMAX'],c['KPUMAX'],c['CAMMAX'],42.]
# Scrambled five-dimensional Sobol points, independent of the fitting stations.
q=qmc.Sobol(5,seed=27012,scramble=True).random_base2(13)
points=qmc.scale(q,lo,hi)
# Non-contact, subminimum load and exact limits. Their results test convention, not tire validity.
edges=[[f,a,k,g,s] for f in (-1,0,.001,.00101,50.,197,667.,1207.) for a in (lo[1],0.,hi[1])
       for k in (lo[2],0.,hi[2]) for g in (0.,hi[3]) for s in (0.,10.)]
sample=evaluate(np.vstack((points,edges)))
assert np.isfinite(sample).all()
np.savetxt(out/'scattered.csv',sample,delimiter=',',header=','.join(cols),comments='',fmt='%.17g')
# A denser evaluation at all eight loads for diagnostic peaks, not training.
rows=[]
for fz in [222,300,445,650,667,890,1000,1112]:
    for axis,q in [('y',np.radians(np.linspace(-12.,12.,2401))), ('x',np.arange(-3500,2501)/10000)]:
        if axis=='y':
            a=q;k=0*q
        else:
            a=0*q;k=q
        fy=tire.evaluate(fz,a,k,0.,10.)[1 if axis=='y' else 0]
        if axis=='y':
            fa=(fy-fy[::-1])/2
            m=np.argmax(fa)
            rows.append([fz,'lat_odd',np.degrees(q[m]),fa[m],fa[m]/fz,False])
        else:
            for name,s in [('drive',1),('brake',-1)]:
                m=np.argmax(s*fy)
                rows.append([fz,name,q[m],fy[m],abs(fy[m])/fz, bool(m in (0,len(q)-1))])
pd.DataFrame(rows,columns=['Fz_N','condition','alpha_deg_or_kappa','peak_force_N','mu','edge_max']).to_csv(
    out/'peaks.csv',float_format='%.14g',index=False)
meta = dict(image=os.getenv('IMAGE_ID'),sources=hashes,reference_script=sha(__file__),
    reference_inputs=checks,rf_manifest=sha(rf/'build.json'),grip_factor=v['grip_scale'],scaled_once=v['scaled_fields'],
    within_declared_domain=len(points),boundary_and_fade=len(edges),lo=lo,hi=hi,rows=len(sample),
    hashes={name:sha(out/name) for name in ('road_parameters.json','scattered.csv','peaks.csv')})
(out/'source.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
print(checks)
print(len(points),'fresh scattered states and',len(edges),'edge cases')
