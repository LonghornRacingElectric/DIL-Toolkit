"""Cross-check the released outputs and embedded chart data."""
import json,re
from html.parser import HTMLParser
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from bench import SRC,DIR,RF,OUT,lua,sha,verify

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.refs=set()
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids
            self.ids.add(attrs['id'])
        if 'href' in attrs:self.refs.add(attrs['href'])
        assert 'src' not in attrs and not tag in ['iframe','object']

def result(name):return json.loads((OUT/(name+'.json')).read_text())
def load(name):return pd.read_csv(OUT/(name+'.csv'))
def rms(y):return np.sqrt(np.mean(np.square(y)))
def main():
    verify()
    for name,h in result('bench')['hashes'].items(): assert sha(DIR/name)==h
    for name,h in result('comparison')['hashes'].items():assert sha(RF/'validation'/name)==h
    meta=result('bench')
    assert meta['input_count']==13518
    assert meta['transient_steps']==8000
    for mode,rep in meta['modes'].items():
        for test,err in rep['max_absolute_error'].items():
            assert max(err.values())<1e-7
    y=load('trim_states').query("model=='extended'")
    assert (y.alpha_deg.abs()<=3).sum()==51 and y.kappa.abs().max()<.02
    assert (y.gamma_deg<0).sum()==28
    turns=load('turns')
    assert len(turns)==195 and turns.max_residual.max()<1.e-6
    assert turns[['case','variant']].duplicated().sum()==0
    assert all(len(g)==13 for _,g in turns.groupby('variant'))
    ts=result('turns')
    assert sha(OUT/'turns.csv')==ts['table'] and sha(DIR/'sensitivity.py')==ts['script']
    for key,g in turns.groupby('variant'):
        v=g.handwheel_deg-g.reference_deg
        np.testing.assert_allclose(v,g.delta_deg,atol=2e-9)
        assert abs(rms(v)-ts['variants'][key]['rms_deg'])<1e-8
        assert abs(v.abs().max()-ts['variants'][key]['max_abs_deg'])<1e-8
    # Re-optimize the scalar directly rather than using the SVD.
    d=pd.read_csv(RF/'validation/pure_slip.csv').query("split=='held_out' and channel=='Long'")
    for r in load('longitudinal').itertuples():
        g=d[d.slip.abs()<=r.max_abs_slip]
        h=g.assign(q=g.slip.abs())
        y=h[h.slip>0].merge(h[h.slip<0],on=['load_N','q'],suffixes=('_p','_n'))
        assert len(y)==r.pairs and len(g)==r.count
        def score(b):
            # Squared distance of each physical pair to the given line.
            return 100*np.sqrt(np.sum((y.mf_N_p*b+y.mf_N_n)**2)/(1+b*b)/np.sum(g.mf_N**2))
        opt=minimize_scalar(score,method='bounded',bounds=(.1,3.),options={'xatol':1.e-12})
        assert opt.success and abs(opt.fun-r.oracle_one_ratio_pct)<1.e-8
        assert abs(opt.x-r.ratio_opt_in_subset)<1.e-7
        assert abs(100*rms(g.table_N-g.mf_N)/rms(g.mf_N)-r.rf_table_pct)<1.e-6
    p=load('lateral_shape')
    for r in load('lateral_scores').itertuples():
        v=p[p.alpha_deg.abs()<=r.max_angle_deg]
        if r.Fz_N!='pooled':v=v[v.Fz_N==int(r.Fz_N)]
        for code in ['peak_only','peak_angle','stiffness','one_term','tapered','rf1']:
            assert abs(100*rms(v[code+'_N']-v.R20_N)/rms(v.R20_N)-getattr(r,code+'_pct'))<1e-8
    z=load('stability')
    assert len(z)==64 and z.current_radius.max()<1 and (z.older_radius>1).sum()==49
    s=result('sdk')
    assert s['stock_example'][2]['tyre_version']==7
    assert s['physics_api']['symbols']['ForcelessTyres']>0
    assert s['physics_api']['symbols']['addFeedbackTorque_non_driven_caution']>0
    tbc=(RF/'build/GameData/Vehicles/LHRe27/R20_R9.tbc').read_text()
    for term in ['LatCurve="R20Lat"','TractiveCurve="R20Drive"','BrakingCurve="R20Brake"']:assert tbc.count(term)==2
    text=(DIR/'Feasibility.html').read_text(encoding='utf-8')
    assert '@@' not in text and 'undefined' not in text and '�' not in text
    html=Links()
    html.feed(text)
    for link in html.refs:
        if link.startswith('https://'):continue
        if link.startswith('#'):assert link[1:] in html.ids
        else: assert (DIR/link).is_file(),link
    data=json.loads(re.search(r'const values=(\{.+\});',text).group(1))
    rt,m=lua('lua51')
    assert len(data)==168
    for key,series in data.items():
        f,g,a=map(int,key.split('_'))
        assert len(series)==101
        for i,value in enumerate(series):
            x,y,_,_,z=m.force(f,np.deg2rad(a),(i-50)/200.,np.deg2rad(g),10.)
            assert max(abs(value[0]-x),abs(value[1]-y))<=.0005001
            assert abs(value[2]-z)<=.0000501
    print('OK 195 solves, six scalar fits, all lateral scores, wheel timing, SDK, links and 16,968 chart points')
if __name__=='__main__': main()
