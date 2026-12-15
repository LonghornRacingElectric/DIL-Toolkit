"""Structural tests against the R20. No AC solver is emulated here.

Each diagnostic allows an arbitrary force at each combination of load and
absolute slip. The only constraint is stated in its name. The optimum is
calculated *on the scored pairs*. It is an optimistic lower limit within that
hypothesis, never a prediction or independent test of a commercial solver.
"""
import json
import numpy as np
import pandas as pd
from bench import (SRC,OUT,RF,P,sha,verify,export_table,save_json,lua)

N=np.linalg.norm
TRAIN=[222,445,667,890,1112]
TEST=[300,650,1000]
def pct(err,y):
    return float(100*N(np.asarray(err))/N(np.asarray(y)))

def load_interp():
    d=pd.read_csv(SRC/'peaks.csv')
    out=[]
    for name,g in d.groupby('condition'):
        base=g[g.Fz_N.isin(TRAIN)]
        for r in g[g.Fz_N.isin(TEST)].itertuples():
            mu=np.interp(r.Fz_N,base.Fz_N,base.mu)
            out.append(dict(condition=name,Fz_N=int(r.Fz_N),reference_mu=r.mu,linear_mu=mu,
                error_pct=100*(mu/r.mu-1),domain_edge_max=bool(r.edge_max)))
    z=pd.DataFrame(out)
    export_table(z,'envelope')
    return {s:float(g.error_pct.abs().max()) for s,g in z.groupby('condition')}

def pairs(d):
    data=d.assign(q=d.slip.abs(),direction=np.sign(d.slip),mag=d.mf_N.abs())
    y=data.pivot(index=['load_N','q'],columns='direction',values='mag').dropna()
    return y[[1.,-1.]]

def project(t,mult):
    # Best scalar a for each row [a,mult*a].
    direction=np.array([1.,mult])
    return np.outer(t@direction,direction)/(1+mult**2)

def best(t):
    u,s,v=np.linalg.svd(t,full_matrices=False)
    b=v[0,1]/v[0,0]
    proj=project(t,b)
    assert b>0 and np.isclose(N(t-proj),s[1],atol=1e-8)
    return b,N(t-proj)

def axial(data):
    a=data[data.channel=='Long']
    assert (a.mf_N*a.slip>0).all()
    full=pairs(a)
    ratio,err=best(full.to_numpy())
    assert len(a)==108 and len(full)==51
    v=full.to_numpy()
    fit=project(v,ratio)
    z=full.rename(columns={1.:'drive_N',-1.:'braking_magnitude_N'}).reset_index()
    z['global_drive_N']=fit[:,0]
    z['global_braking_magnitude_N']=fit[:,1]
    export_table(z,'matched_slips')
    rows=[]
    for max_slip in [.05,.08,.10,.15,.25,.35]:
        d=a[a.slip.abs()<=max_slip]
        paired=pairs(d)
        t=paired.to_numpy()
        b,minimum=best(t)
        # Unpaired negatives beyond the drive range are assigned zero error.
        by_load=np.sqrt(sum(best(g.to_numpy())[1]**2 for l,g in paired.groupby(level=0)))
        rows.append(dict(max_abs_slip=max_slip,count=len(d),pairs=len(t),free_unpaired=len(d)-2*len(t),
            ratio_opt_in_subset=b,rf_table_pct=pct(d.residual_N,d.mf_N),
            oracle_one_ratio_pct=100*minimum/N(d.mf_N),
            oracle_fixed_full_ratio_pct=pct(t-project(t,ratio),d.mf_N),
            oracle_loadwise_ratio_pct=100*by_load/N(d.mf_N),
            oracle_equal_pct=pct(t-project(t,1.),d.mf_N)))
    export_table(pd.DataFrame(rows),'longitudinal')
    return rows

def lateral(data):
    x=data[data.channel=='Lat']
    assert (x.mf_N*x.slip>0).all()
    rows=[]
    for lim in [3.,6.,12.]:
        y=x[x.slip.abs()<=lim]
        t=pairs(y).to_numpy()
        assert 2*len(t)==len(y)
        exact=N(t-project(t,1))
        actual=N(y.residual_N)
        rows.append(dict(angle_deg=lim,count=len(y),rf_table_pct=pct(y.residual_N,y.mf_N),
                         symmetric_floor_pct=100*exact/N(y.mf_N),
                         rms_even_N=exact/np.sqrt(len(y)),
                         rms_shape_N=np.sqrt((actual**2-exact**2)/len(y))))
    export_table(pd.DataFrame(rows),'lateral')
    return rows

def combined(road):
    d=road[road.load_N.isin(TEST)&(road.alpha_deg!=0)&(road.kappa!=0)].copy()
    rows=[]
    for gamma,g in d.groupby('gamma_deg'):
        t=g.assign(q=g.kappa.abs(),sign=np.sign(g.kappa)).pivot(
            index=['load_N','alpha_deg','q'],columns='sign',values='Fy_N')
        assert np.isfinite(t).all().all()
        for k in [0,.05,.10,.15]:
            v=t if k==0 else t[t.index.get_level_values('q')==k]
            p=v.mean(axis=1)
            diff=v.sub(p,axis=0)
            rows.append(dict(gamma_deg=int(gamma),abs_kappa='all' if k==0 else k,pairs=len(v),
                same_Fy_for_both_signs_floor_pct=pct(diff.to_numpy(),v.to_numpy()),
                worst_pair_difference_N=float(np.max(abs(v[1.]-v[-1.])))))
    export_table(pd.DataFrame(rows),'combined')
    # A single clear example at the nominal load. Include all three wrench components.
    nom=road[(road.load_N==667)&(road.alpha_deg==6)&(road.gamma_deg==0)]
    export_table(nom,'corner_example')
    return rows

def local_slopes(model):
    out=[]
    for f in sorted(TEST+TRAIN):
        h=1e-6
        force=model.force
        cx=(force(f,0,h,0,10)[0]-force(f,0,-h,0,10)[0])/(2*h)
        cy=(force(f,h,0,0,10)[1]-force(f,-h,0,0,10)[1])/(2*h)
        my=(force(f,h,0,0,10)[4]-force(f,-h,0,0,10)[4])/(2*h)
        sx,sy=model.lengths(f,0.)
        out.append(dict(Fz_N=f,Ck_N=cx,Ca_N_rad=cy,Ca_N_deg=cy*np.pi/180,
                        dMz_da_Nm_rad=my,local_trail_mm=-1000*my/cy,
                        relax_x_m=sx,relax_y_m=sy))
    export_table(pd.DataFrame(out),'slopes')
    return out

def isolates(model):
    # How much difference do sign-dependent kappa terms make at the
    # wheel states of the steady inverse solves? Compare at fixed state only.
    d=pd.read_csv(OUT/'trim_states.csv')
    rows=[]
    for name,y in d.groupby('model'):
        x=[]
        for r in y.itertuples():
            pos=model.force(r.Fz_N,np.radians(r.alpha_deg),r.kappa,np.radians(r.gamma_deg),r.speed_mps)
            neg=model.force(r.Fz_N,np.radians(r.alpha_deg),-r.kappa,np.radians(r.gamma_deg),r.speed_mps)
            x.append([pos[0],pos[1],pos[4],.5*(pos[0]+neg[0]),.5*(pos[1]-neg[1]),.5*(pos[4]-neg[4])])
        z=np.array(x)
        for i,channel in enumerate(('Fx','Fy','Mz')):
            rows.append(dict(model=name,channel=channel,N=len(z),relative_rms_pct=pct(z[:,3+i],z[:,i]),
                rms_si=np.sqrt(np.mean(z[:,i+3]**2)),max_abs_si=np.max(abs(z[:,i+3]))))
    export_table(pd.DataFrame(rows),'steady_sign_sensitivity')
    return rows

def main():
    verify()
    rt,model=lua()
    road=pd.read_csv(RF/'inputs/road.csv')
    table=pd.read_csv(RF/'validation/pure_slip.csv')
    held=table[table.split=='held_out']
    assert len(held)==180 and set(held.load_N)==set(TEST)
    assert set(pd.read_csv(RF/'inputs/fit.csv').load_N)==set(TRAIN)
    for channel,tag,slip,opposite in [('Lat','Fy_N','alpha_deg','kappa'),('Long','Fx_N','kappa','alpha_deg')]:
        sample=road[road.load_N.isin(TEST)&(road.gamma_deg==0)&(road[opposite]==0)&(road[slip]!=0)]
        r=held[held.channel==channel]
        lhs=sample[['load_N',slip,tag]].to_numpy()
        rhs=r[['load_N','slip','mf_N']].to_numpy()
        np.testing.assert_allclose(lhs[np.lexsort((lhs[:,1],lhs[:,0]))],
                                   rhs[np.lexsort((rhs[:,1],rhs[:,0]))],atol=1e-5)
        np.testing.assert_allclose(r.mf_N+r.residual_N,r.table_N,atol=1e-5)
    data=dict(hashes={k:sha(RF/'validation'/k) for k in ['pure_slip.csv','native_trim.csv','coupled_trim.csv']},
              test_loads=TEST,train_loads=TRAIN,envelope=load_interp(),lateral=lateral(held),
              longitudinal=axial(held),combined=combined(road),slopes=local_slopes(model),
              steady_sign_sensitivity=isolates(model))
    save_json('comparison',data)
    print(data['envelope'])
    for s in ('lateral','longitudinal','steady_sign_sensitivity'):
        print(pd.DataFrame(data[s]).round(4).to_string(index=False))
if __name__=='__main__': main()
