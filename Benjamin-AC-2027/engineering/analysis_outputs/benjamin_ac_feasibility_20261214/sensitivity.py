"""Matched-turn perturbations. Uses actual reduced BobSim linkage, MF, LSD,
and alignment. These cases change a single law each. None emulates AC."""
from pathlib import Path
import sys,json,os
import numpy as np
import pandas as pd
sys.path.insert(0,'/export/tools')
import trim,coupled
from trim import SHA,VAL,solve

ROOT=Path('/work')
OUT=ROOT/'results'
OUT.mkdir(exist_ok=True)
BASE=trim.MF
assert coupled.MF is BASE
modes=['signed','even_fy_k','odd_fx_k','no_mz','no_camber','all_angle_110',
       'front_angle_110','front_angle_090','same_shape','odd_fy_zero_camber','one_term','tapered','fixed_trail','load_trail','equal_drive']
LOCK=coupled.transfer
# Use a single normalized curve only for the odd pure lateral part. This
# preserves the actual camber, lateral offset and combination increments.
peaks=pd.read_csv(OUT/'lateral_stations.csv')
assert peaks.Fz_N.tolist()==[222,445,667,890,1112]
coef=json.loads((OUT/'shape.json').read_text())['lateral']['one_term_coefficient']
trail0=float(peaks.loc[peaks.Fz_N==667,'local_trail_mm'].iloc[0])
peak_angle=np.deg2rad(float(peaks.loc[peaks.Fz_N==667,'alpha_deg_or_kappa'].iloc[0]))
mu0=float(peaks.loc[peaks.Fz_N==667,'mu'].iloc[0])

class Adjusted:
    def __init__(self,mode):
        assert mode in modes
        self.mode=mode
    def __getattr__(self,name):
        return getattr(BASE,name)
    def evaluate(self,f,a,k,g,v):
        x=self.mode
        if x=='no_camber':
            g=np.zeros_like(g)
        out=list(BASE.evaluate(f,a,k,g,v))
        if x=='even_fy_k':
            out[1]=.5*(out[1]+BASE.forces(f,a,-k,g)[1])
        elif x=='odd_fx_k':
            out[0]=.5*(out[0]-BASE.forces(f,a,-k,g)[0])
        elif x=='no_mz':
            out[4]=out[4]*0.
        elif x in ['all_angle_110','front_angle_110','front_angle_090']:
            scale=dict(all_angle_110=[1.1]*4,front_angle_110=[1.1,1.1,1.,1.],
                       front_angle_090=[.9,.9,1.,1.])[x]
            assert len(f)==4
            out[1]=BASE.forces(f,a*np.array(scale),k,g)[1]
        elif x in ['fixed_trail','load_trail']:
            t=trail0 if x=='fixed_trail' else np.interp(f,peaks.Fz_N,peaks.local_trail_mm)
            out[4]=-out[1]*t/1000.
        elif x in ['same_shape','one_term','tapered','odd_fy_zero_camber']:
            y1=BASE.forces(f,a,0.,0.)[1]
            y2=BASE.forces(f,-a,0.,0.)[1]
            if x!='odd_fy_zero_camber':
                alpha=a
                if x=='one_term':
                    alpha=a*(1+coef*(f/667-1))
                elif x=='tapered':
                    ratio=np.interp(f,peaks.Fz_N,peaks.shape_ratio)
                    alpha=a*(1+(ratio-1)*np.maximum(0.,1-(a/peak_angle)**2))
                nom=.5*(BASE.forces(667.,alpha,0.,0.)[1]-BASE.forces(667.,-alpha,0.,0.)[1])
                substitute=nom*f*np.interp(f,peaks.Fz_N,peaks.mu)/(667.*mu0)
                out[1]=out[1]-.5*(y1-y2)+substitute
            else:
                out[1]=out[1]-.5*(y1+y2)
        return tuple(out)
    def forces(self,f,a,k,g):
        return self.evaluate(f,a,k,g,10.)[:2]

def use(tag):
    coupled.transfer=(lambda torque,dw: 0.) if tag=='equal_drive' else LOCK
    trim.MF=coupled.MF=BASE if tag in ['signed','equal_drive'] else Adjusted(tag)

def main():
    src=VAL/'native_turns.csv'
    prior=json.loads((VAL/'coupled_trim.json').read_text())
    assert coupled.provenance(src)==prior
    baseline=pd.read_csv(VAL/'coupled_trim.csv').set_index('case')
    equal=pd.read_csv(VAL/'native_trim.csv').set_index('case')
    model=coupled.extended(True)
    guess=coupled.extended(False)
    out=[]
    nloads=['fl_N','fr_N','rl_N','rr_N']
    gcols=[i.split('_')[0]+'_gamma_deg' for i in nloads]
    for item in pd.read_csv(src).to_dict('records'):
        use('signed')
        _,seed=solve(guess,item)
        base,sol=solve(model,item,seed)
        old=baseline.loc[item['case']]
        for key in ['steer_handwheel_deg','roll_deg','drive_Nm','beta_left_deg',*nloads]:
            assert abs(base[key]-old[key])<1e-5,(item['case'],key,base[key],old[key])
        for tag in modes:
            use(tag)
            r=base if tag=='signed' else solve(model,item,sol)[0]
            assert r['valid'],(item['case'],tag,r['residual_norm'])
            if tag=='equal_drive':
                expected=equal.loc[item['case']].sensitivity_mz_rack_left_mm*360./87.9
                assert abs(r['steer_handwheel_deg']-expected)<1e-5
            if tag=='no_mz':
                assert abs(r['steer_handwheel_deg']-old.lsd_without_mz_steer_deg)<1e-5
            out.append(dict(case=item['case'],variant=tag,speed_mps=item['speed_mps'],ay_g=base['ay_g'],
                    handwheel_deg=r['steer_handwheel_deg'],reference_deg=base['steer_handwheel_deg'],
                    observed_rf1_deg=item['steer_handwheel_deg'],
                    delta_deg=r['steer_handwheel_deg']-base['steer_handwheel_deg'],
                    delta_roll_deg=r['roll_deg']-base['roll_deg'],delta_beta_deg=r['beta_left_deg']-base['beta_left_deg'],
                    delta_front_share_pp=100*(r['front_lltd']-base['front_lltd']),
                    peak_load_delta_N=max(abs(r[k]-base[k]) for k in nloads),
                    max_residual=r['residual_norm'],min_load=min(r[k] for k in nloads),max_load=max(r[k] for k in nloads),
                    n_gamma_negative=sum(int(r[k]<0) for k in gcols)))
        print('Verified',item['case'],len(modes),'conditions',flush=True)
    d=pd.DataFrame(out)
    assert len(d)==13*len(modes) and d.min_load.min()>=222 and d.max_load.max()<=1112
    d.to_csv(OUT/'turns.csv',float_format='%.12g',index=False)
    def stats(g,q):
        return dict(count=len(g),max_abs_deg=float(q.abs().max()),rms_deg=float(np.sqrt(np.mean(q**2))),
                    worst_turn=g.loc[q.abs().idxmax(),'case'],max_abs_beta_deg=float(g.delta_beta_deg.abs().max()),
                    max_abs_roll_deg=float(g.delta_roll_deg.abs().max()),max_load_delta_N=float(g.peak_load_delta_N.max()))
    findings={tag:stats(g,g.delta_deg) for tag,g in d.groupby('variant')}
    actual=d[d.variant=='signed']
    diff=(actual.observed_rf1_deg-actual.handwheel_deg)
    ref=dict(max_abs_deg=float(diff.abs().max()),rms_deg=float(np.sqrt(np.mean(diff**2))))
    result=dict(variants=findings,rf1_vs_extended=ref,source=prior,
        image=os.getenv('IMAGE_ID'),script=SHA(Path(__file__)),trims=SHA(VAL/'coupled_trim.csv'),
        peaks=SHA(OUT/'lateral_stations.csv'),shape=SHA(OUT/'shape.json'),equal=SHA(VAL/'native_trim.csv'),table=SHA(OUT/'turns.csv'),
        max_residual=float(d.max_residual.max()),
        note='Directional perturbations of the extended BobSim reduced equilibrium, not AC predictions.')
    (OUT/'turns.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(pd.DataFrame(findings).T[['rms_deg','max_abs_deg','worst_turn']].to_string())
    print('rf1_vs_extended',ref)
if __name__=='__main__': main()
