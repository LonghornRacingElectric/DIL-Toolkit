"""Physics requirements for the first AC test. These are purposely simple
hypotheses calibrated only at five loads. None is claimed to be AC code."""
import numpy as np
import pandas as pd
from bench import SRC,OUT,RF,lua,verify,save_json,export_table
from compare import TRAIN,TEST,best,pct,N

def lateral(m):
    peaks=pd.read_csv(SRC/'peaks.csv').query("condition=='lat_odd' and Fz_N in @TRAIN")
    a=peaks.merge(pd.read_csv(OUT/'slopes.csv'),on='Fz_N').sort_values('Fz_N')
    assert a.Fz_N.tolist()==TRAIN
    nom=a[a.Fz_N==667].iloc[0]
    a['shape_ratio']=(a.Ca_N_rad/a.peak_force_N)/(nom.Ca_N_rad/nom.peak_force_N)
    a['normalized_stiffness_rad_inv']=a.Ca_N_rad/a.peak_force_N
    export_table(a,'lateral_stations')
    # Simple one-parameter slope versus load regression through the nominal station.
    q=a.Fz_N/667-1
    coef=float(q@(a.shape_ratio-1)/(q@q))
    def curve(angle):
        t=np.deg2rad(angle)
        return .5*(m.force(667,t,0,0,10)[1]-m.force(667,-t,0,0,10)[1])/nom.peak_force_N
    held=pd.read_csv(RF/'validation/pure_slip.csv').query("split=='held_out' and channel=='Lat'")
    assert sorted(held.load_N.unique())==TEST
    out=[]
    for r in held.itertuples():
        load=r.load_N
        aa=r.slip
        scale=load*np.interp(load,a.Fz_N,a.mu)
        ratio=np.interp(load,a.Fz_N,a.shape_ratio)
        # Additional examples show how much a single load term can help. The
        # tapered case fixes the nominal peak angle and post-peak shape.
        out.append(dict(Fz_N=load,alpha_deg=aa,R20_N=r.mf_N,rf1_N=r.table_N,
                   peak_only_N=scale*curve(aa),
                   peak_angle_N=scale*curve(aa*nom.alpha_deg_or_kappa/np.interp(load,a.Fz_N,a.alpha_deg_or_kappa)),
                   stiffness_N=scale*curve(aa*ratio),
                   one_term_N=scale*curve(aa*(1+coef*(load/667-1))),
                   tapered_N=scale*curve(aa*(1+(ratio-1)*max(0,1-(aa/nom.alpha_deg_or_kappa)**2)))))
    d=pd.DataFrame(out)
    export_table(d,'lateral_shape')
    scores=[]
    for lim in [3,6,12]:
        for load in [0]+TEST:
            z=d[d.alpha_deg.abs()<=lim]
            if load: z=z[z.Fz_N==load]
            scores.append(dict(Fz_N='pooled' if load==0 else load,max_angle_deg=lim,count=len(z),
                **{key[:-2]+'_pct':pct(z[key]-z.R20_N,z.R20_N) for key in d.columns[3:]}))
    export_table(pd.DataFrame(scores),'lateral_scores')
    return dict(training_loads=TRAIN,test_loads=TEST,one_term_coefficient=coef,
        results=[r for r in scores if r['Fz_N']=='pooled'],
        note='One R20 odd lateral shape at nominal load. Synthetic examples, no AC equations. Holdout by load, exploratory model choices.')
def definitions(m):
    # Alternative slip definitions. Each has different physical points. Do not
    # compare these numbers to rF's separate discrete test or infer AC code.
    out=[]
    for name,offset_p,offset_n in [('hub',0,0),('circumference',1,1),('max',1,0),('average',.5,.5)]:
        q=np.arange(1,201)*.001
        drive=q/(1-q*offset_p)
        brake=-q/(1+q*offset_n)
        t=np.array([[m.force(f,0,a,0,10)[0],-m.force(f,0,b,0,10)[0]] for f in TEST
                    for a,b in zip(drive,brake)])
        b,err=best(t)
        out.append(dict(denominator=name,paired_rows=len(t),max_road_kappa=max(drive),min_road_kappa=min(brake),
                        best_ratio=b,best_possible_pct=100*err/N(t)))
    export_table(pd.DataFrame(out),'slip_conventions')
    return out
def signs(m):
    rows=[]
    for f in [667]+TEST:
        for a in [0.,3.,6.,12.]:
            for q in [.05,.10,.15]:
                v=np.array([[m.force(f,np.deg2rad(s*a),t*q,0,10)[1] for t in [-1,1]] for s in [1,-1]])
                d=v[:,1]-v[:,0]
                rows.append(dict(Fz_N=f,alpha_magnitude_deg=a,abs_kappa=q,Fy_positive_angle_brake_N=v[0,0],
                    Fy_positive_angle_drive_N=v[0,1],Fy_negative_angle_brake_N=v[1,0],Fy_negative_angle_drive_N=v[1,1],
                    drive_minus_brake_even_in_angle_N=.5*(d[0]+d[1]),drive_minus_brake_odd_in_angle_N=.5*(d[0]-d[1])))
    d=pd.DataFrame(rows)
    export_table(d,'sign_decomposition')
    h=d[(d.Fz_N!=667)&(d.alpha_magnitude_deg>0)]
    w=h.drive_minus_brake_even_in_angle_N
    v=h.drive_minus_brake_odd_in_angle_N
    frac=float((w@w)/(w@w+v@v))
    return dict(even_in_angle_fraction_of_squared_difference=frac,
        nominal=d[(d.Fz_N==667)&(d.alpha_magnitude_deg==6)&(d.abs_kappa==.1)].to_dict('records')[0])
def main():
    verify()
    rt,m=lua()
    result=dict(lateral=lateral(m),slip_denominators=definitions(m),combined_asymmetry=signs(m))
    save_json('shape',result)
    print(pd.DataFrame(result['lateral']['results']).round(4).to_string(index=False))
    print(result['combined_asymmetry'])
if __name__=='__main__': main()
