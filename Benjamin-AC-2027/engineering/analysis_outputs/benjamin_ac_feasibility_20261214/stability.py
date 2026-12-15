"""Single free wheel with fixed hub speed. This checks sensitivity to a force
delay in an illustrative explicit integrator. Neither game's solver is used."""
import numpy as np
import pandas as pd
from scipy.linalg import expm
from bench import P, lua, save_json, export_table, verify

DT=.003
R=P['UNLOADED_RADIUS']
def jacobian(fn):
    out=[]
    for dv in np.diag([1.e-5,1.e-7]):
        out.append((fn(dv)-fn(-dv))/(2*np.max(dv)))
    return np.stack(out,axis=1)
def radius(m):
    return float(max(abs(np.linalg.eigvals(m))))
def calc(m,f,v,j):
    vx=np.hypot(v,.5)
    sx,sy=m.lengths(f,0.)
    def fx(k): return m.force(f,0,k,0,v)[0]
    slope=(fx(1.e-6)-fx(-1.e-6))/2.e-6
    def split(dt,older):
        a=np.exp(-vx*dt/sx)
        b=R*(1-a)/vx
        d=dt*R*slope/j
        return np.array([[1,-d] if older else [1-d*b,-d*a],[b,a]])
    # Linearize around the zero-slip equilibrium. omega below is a perturbation.
    assert abs(fx(0))<1e-10
    def nonlinear(q,older):
        omega,k=q
        _,_,_,kp=m.advance(float(k*sx),0,DT,f,v,0,v/R+omega,0)
        return np.array([omega-DT*R/j*fx(k if older else kp),kp])
    for older in [True,False]:
        actual=jacobian(lambda q:nonlinear(q,older))
        np.testing.assert_allclose(split(DT,older),actual,rtol=1e-6,atol=1e-7)
    exact=expm(DT*np.array([[0,-R*slope/j],[R/sx,-vx/sx]]))
    a=split(DT,False)
    delayed=split(DT,True)
    pert=np.array([.0001*v/R,0.])
    x=pert
    y=pert
    for i in range(10):
        x=nonlinear(x,False)
        y=nonlinear(y,True)
    return dict(Fz_N=f,v_mps=v,J_kgm2=j,dt_s=DT,sigma_x_m=sx,Ck_N=slope,
                instantaneous_explicit_radius=abs(1-DT*R**2*slope/(j*vx)),
                current_radius=radius(a),older_radius=radius(delayed),
                current_8step_radius=radius(np.linalg.matrix_power(split(DT/8,False),8)),
                exact_linear_radius=radius(exact),
                current_30ms_spin_error_pct=100*R*x[0]/v,older_30ms_spin_error_pct=100*R*y[0]/v)
def main():
    verify()
    rt,m=lua()
    z=pd.DataFrame([calc(m,f,v,j) for f in [222,300,445,650,667,890,1000,1112]
                    for v in (10.,16.5,23.,40.) for j in (.02,.13)])
    export_table(z,'stability')
    nominal=z[(z.Fz_N==667)&(z.v_mps==16.5)]
    print(nominal.round(5).to_string(index=False))
    counts={c:int((z[c]>1).sum()) for c in z.columns if 'radius' in c}
    assert counts['exact_linear_radius']==0
    print(counts)
    save_json('stability',dict(conditions=len(z),dt=DT,radius_m=R,
        unstable_count=counts,nominal=nominal.to_dict('records'),
        note='Fixed hub, no brakes or rear driveline, isolated front. Synthetic integration sensitivity, no game solver.'))
if __name__=='__main__': main()
