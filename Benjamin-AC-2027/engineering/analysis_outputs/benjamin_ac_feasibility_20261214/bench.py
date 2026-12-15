"""Validate an independent Lua R20 kernel with local reference states.

The host calls Lua once per timing batch. Samples and steered states are kept
out of game folders. Run from any directory with Python 3.12, numpy, pandas
and Lupa wheels providing both Lua 5.1 and LuaJIT 2.1.
"""
from pathlib import Path
import hashlib, json, platform, sys, time
import numpy as np
import pandas as pd
import lupa
from lupa import lua51, luajit21

DIR=Path(__file__).resolve().parent
RF=DIR.parents[1]/'DIL-Toolkit/rfactor1'
SRC=DIR/'reference'
OUT=DIR/'results'
OUT.mkdir(exist_ok=True)
P=json.loads((SRC/'road_parameters.json').read_text())
META=json.loads((SRC/'source.json').read_text())
WHEELS=('fl','fr','rl','rr')
NAMES=['Fx_N','Fy_N','Mx_Nm','My_Nm','Mz_Nm']
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def verify():
    for k,h in META['hashes'].items(): assert sha(SRC/k)==h,k
    for k,ref in META['reference_inputs'].items():
        assert sha(RF/'inputs'/(k+'.csv'))==ref['sha256']
    assert sha(RF/'build.json')==META['rf_manifest']
    assert sha(DIR/'reference.py')==META['reference_script']
    return True

def lua(mode='jit'):
    rt=(lua51 if mode=='lua51' else luajit21).LuaRuntime(register_eval=False,
                                                            register_builtins=False)
    if mode=='jit_off': rt.execute('jit.off()')
    mod=rt.execute((DIR/'r20.lua').read_text())(rt.table_from(P))
    return rt,mod

def export_table(df,name):
    df.to_csv(OUT/(name+'.csv'),float_format='%.12g',index=False,lineterminator='\n')
def save_json(name,value):
    (OUT/(name+'.json')).write_text(json.dumps(value,indent=2,sort_keys=True,
                                      allow_nan=False)+'\n',newline='\n')
def target(d):
    return np.column_stack((d.load_N,np.deg2rad(d.alpha_deg),d.kappa,np.deg2rad(d.gamma_deg),
                            np.full(len(d),10.),d[NAMES]))
def maxerr(model, test):
    z=np.array([model.force(*t[:5]) for t in test])
    assert np.isfinite(z).all()
    d=np.abs(z-test[:,5:])
    assert d.max()<1e-7,d.max(axis=0)
    return {k:float(i) for k,i in zip(NAMES,d.max(axis=0))}

def holds(model):
    rows=[]
    for name in ('native','coupled'):
        t=pd.read_csv(RF/'validation'/f'{name}_trim.csv')
        assert t.valid.all() and len(t)==13
        for rec in t.to_dict('records'):
            for w in WHEELS:
                def field(k): return rec[w+'_'+k]
                q=(field('N'),np.deg2rad(field('slip_deg')),field('kappa'),
                   np.deg2rad(field('gamma_deg')),rec['speed_mps'])
                z=model.force(*q)
                rows.append(dict(model='base' if name=='native' else 'extended',turn=rec['case'],wheel=w,
                    Fz_N=q[0],alpha_deg=field('slip_deg'),kappa=q[2],gamma_deg=field('gamma_deg'),speed_mps=q[4],
                    Fx_N=field('Fx_N'),Fy_N=field('Fy_N'),Mz_Nm=field('Mz_Nm'),error_Fx=z[0]-field('Fx_N'),
                    error_Fy=z[1]-field('Fy_N'),error_Mz=z[-1]-field('Mz_Nm'),
                    camber_in_tir_range=bool(P['CAMMIN']<=q[3]<=P['CAMMAX'])))
    d=pd.DataFrame(rows)
    assert d[['error_Fx','error_Fy','error_Mz']].abs().max().max()<1e-5
    export_table(d,'trim_states')
    return {k:dict(rows=len(y),within_3_deg=int((y.alpha_deg.abs()<=3.).sum()),
                   max_abs_angle_deg=float(y.alpha_deg.abs().max()),max_abs_kappa=float(y.kappa.abs().max()),
                   min_Fz_N=float(y.Fz_N.min()),max_Fz_N=float(y.Fz_N.max()),
                   negative_camber_count=int((y.gamma_deg<0).sum()),
                   max_error_stored=float(y[['error_Fx','error_Fy','error_Mz']].abs().max().max()))
            for k,y in d.groupby('model')}

def transient(model):
    # Check the result against the closed-form response after a step, incl.
    # BobLib regularization. This is not the steady-state benchmark chassis.
    rows=[]
    for f in [222,300,445,650,667,890,1000,1112]:
        for speed in [5.,10.,16.5,23.,40.]:
            for g in [0.,np.radians(4.)]:
                sx,sy=model.lengths(f,g)
                x=P['UNLOADED_RADIUS']*P['PTX1']*f/P['FNOMIN']
                y=P['UNLOADED_RADIUS']*P['PTY1']*np.sin(2*np.arctan(f/(P['PTY2']*P['FNOMIN'])))*(1-P['PKY3']*abs(g))
                assert abs(x-sx)<1e-12 and abs(y-sy)<1e-12
                vx=np.hypot(speed,.5);omega=1.07*speed/P['UNLOADED_RADIUS']
                vy=-speed*np.tan(np.radians(3.))
                u,v=0.,0.
                for j in range(1,101):
                    u,v,a,k=model.advance(u,v,.003,f,speed,vy,omega,g)
                    kt=.07*speed/vx*(-np.expm1(-j*.003*vx/sx))
                    at=np.arctan((-vy)/vx*(-np.expm1(-j*.003*vx/sy)))
                    assert abs(k-kt)<1e-12 and abs(a-at)<1e-12
                rows.append(dict(Fz_N=f,v_mps=speed,gamma_deg=np.degrees(g),sigma_x_m=sx,sigma_y_m=sy,
                                 t63_x_ms=1e3*sx/vx,t63_y_ms=1e3*sy/vx))
    export_table(pd.DataFrame(rows),'relaxation')
    return len(rows)*100

def timed(mode,rt,model,d):
    batch=rt.execute((DIR/'run_batch.lua').read_text())
    # Preload all arguments as native numbers. The loop consumes all five outputs.
    columns=[rt.table_from([float(u) for u in col]) for col in d[:,:5].T]
    loops=6 if mode=='jit' else 3
    steps=loops*(len(d)//4)
    assert len(d)==8192 and len(d)%4==0
    times=[]
    for dynamic in [False,True]:
        base=np.array(batch(model,*columns,1,dynamic))
        if not dynamic:
            np.testing.assert_allclose(base,d[:,5:].sum(axis=0),atol=1e-7,rtol=1e-11)
        batch(model,*columns,2,dynamic)
        for j in range(11):
            t0=time.perf_counter_ns()
            ret=batch(model,*columns,loops,dynamic)
            elapsed_ns=time.perf_counter_ns()-t0
            np.testing.assert_allclose(np.array(ret)/loops,base,atol=1e-6,rtol=1e-9)
            times.append(dict(mode=mode,relaxation=dynamic,trial=j+1,steps=steps,
                              four_wheel_us=elapsed_ns/(steps*1000)))
    return times

def main():
    verify()
    scattered=np.loadtxt(SRC/'scattered.csv',delimiter=',',skiprows=1)
    split=META['within_declared_domain']
    road,fit=(target(pd.read_csv(RF/'inputs'/s)) for s in ['road.csv','fit.csv'])
    tests={'scattered':scattered[:split],'edges':scattered[split:],'road':road,'fit':fit}
    report={'platform':platform.platform(),'cpu':platform.processor(),
            'python':sys.version.split(' ')[0],'lupa':lupa.__version__,'input_count':sum(map(len,tests.values())),
            'states':{n:len(d) for n,d in tests.items()},'modes':{},
            'hashes':{k:sha(DIR/k) for k in ['r20.lua','run_batch.lua','bench.py']},
            'note':'No AC engine calls. Wall-clock batch averages per four tires, not frame deadlines.'}
    timing=[]
    for mode in ['jit','jit_off','lua51']:
        rt,model=lua(mode)
        rtmode=rt.eval("jit and jit.version or _VERSION")
        if mode=='jit': assert rt.eval('(jit.status())') is True
        if mode=='jit_off': assert rt.eval('(jit.status())') is False
        report['modes'][mode]={'engine':rtmode,'max_absolute_error':
            {key:maxerr(model,d) for key,d in tests.items()}}
        if mode=='jit':
            report['matched_wheel_states']=holds(model)
            report['transient_steps']=transient(model)
        timing.extend(timed(mode,rt,model,scattered[:split]))
    df=pd.DataFrame(timing)
    export_table(df,'timings')
    group=df.groupby(['mode','relaxation']).four_wheel_us.agg(['min','median','max']).reset_index()
    report['batch_times_us']=group.to_dict('records')
    save_json('bench',report)
    print(report['states'],report['matched_wheel_states'])
    print(group.to_string(index=False))

if __name__=='__main__': main()
