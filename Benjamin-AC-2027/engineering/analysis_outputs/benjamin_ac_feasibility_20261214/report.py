"""Render the independent feasibility study without network calls or game access."""
from pathlib import Path
import json, re
import numpy as np
import pandas as pd
from bench import DIR, RF, SRC, OUT, P, verify, lua, sha
from compare import TRAIN,TEST

def read(name):
    return json.loads((OUT/(name+'.json')).read_text())
def series(m):
    # Force surfaces at pressure/compound fixed. All values rounded only for display.
    result={}
    for f in sorted(TRAIN+TEST):
        for g in [0,2,4]:
            for a in [-12,-6,-3,0,3,6,12]:
                values=[]
                for i in range(-50,51):
                    x,y,mx,my,z=m.force(f,np.deg2rad(a),i/200.,np.deg2rad(g),10)
                    values.append([round(x,3),round(y,3),round(z,4)])
                result[f'{f}_{g}_{a}']=values
    return result

def benchmarks():
    base,ext,road=[pd.read_csv(RF/'validation'/(s+'.csv')).set_index('case') for s in
                   ['native_trim','coupled_trim','native_turns']]
    def err(ref):
        d=road-ref
        loads=d[['fl_N','fr_N','rl_N','rr_N']].values
        return dict(load_rms=float(np.sqrt((loads**2).mean())),
                    steering=float(d.steer_handwheel_deg.abs().max()),
                    roll=float(d.roll_deg.abs().max()),transfer_pp=float(100*d.front_lltd.abs().max()))
    yaw=pd.read_csv(RF/'validation/response.csv')
    yaw=yaw[yaw.channel=='yaw_rad_s']
    assert len(yaw)==3,yaw
    f=pd.read_csv(RF/'validation/combined_fine.csv')
    g=pd.read_csv(RF/'validation/combined_rebalanced_fine.csv')
    meta=dict(base=err(base),extended=err(ext),yaw=yaw[['Hz','coupled_gain_delta_pct','coupled_phase_delta_deg']].to_dict('records'),
              brake=dict(in_game_min=float(f.front_inside_rad_s.min()),ref_min=float(f.ref_front_inside_rad_s.min()),
                         rebalanced_min=float(g.ref_front_inside_rad_s.min()),outside=int((~f.in_load_and_ref_slip_range).sum()),total=len(f)))
    return meta
def main():
    verify()
    rt,m=lua()
    cmp,bench,shape,turns,stab,sdk=map(read,['comparison','bench','shape','turns','stability','sdk'])
    assert turns['table']==sha(OUT/'turns.csv') and turns['script']==sha(DIR/'sensitivity.py')
    assert turns['peaks']==sha(OUT/'lateral_stations.csv') and turns['shape']==sha(OUT/'shape.json')
    assert turns['trims']==sha(RF/'validation/coupled_trim.csv')
    for name,h in cmp['hashes'].items(): assert sha(RF/'validation'/name)==h
    for name,h in bench['hashes'].items(): assert sha(DIR/name)==h
    meta=benchmarks()
    (OUT/'baseline.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
    e=meta['extended']
    assert abs(e['steering']-turns['rf1_vs_extended']['max_abs_deg'])<1e-5
    prompt=(DIR/'page.html.in').read_text(encoding='utf-8')
    review=OUT/'verification.json'
    reproduced=review.is_file()
    if reproduced:
        prior=json.loads(review.read_text())
        reproduced=all((DIR/k).is_file() and sha(DIR/k)==h for k,h in prior['sha256'].items())
    if not reproduced:
        prompt=prompt.replace('<a href="results/verification.json">Reproduction check</a>','')
    replace={}
    def add(k,value):
        assert k not in replace,k
        replace[k]=str(value)
    add('series',json.dumps(series(m),separators=(',',':'),allow_nan=False))
    def row(vals):
        return '<tr>'+''.join(f'<td>{v}</td>' for v in vals)+'</tr>'
    def percent(v):return f'{v:.2f}%'
    add('fit', ''.join(row([f'±{r["max_angle_deg"]}°',r['count'],*map(percent,[r['rf1_pct'],r['peak_only_pct'],
        r['one_term_pct'],r['tapered_pct']])]) for r in shape['lateral']['results']))
    add('long',''.join(row([('−35 to +25%' if r['max_abs_slip']==.35 else f'±{100*r["max_abs_slip"]:.0f}%'),
        r['count'],percent(r['rf_table_pct']),percent(r['oracle_one_ratio_pct']),
        percent(r['oracle_fixed_full_ratio_pct']),f'{r["ratio_opt_in_subset"]:.3f}']) for r in cmp['longitudinal']))
    names={'equal_drive':'Equal rear torque in place of clutch LSD','no_mz':'Omit tire aligning moment',
           'front_angle_090':'Front lateral force at 90% of slip angle',
           'front_angle_110':'Front lateral force at 110% of slip angle',
           'all_angle_110':'All lateral forces at 110% of slip angle',
           'fixed_trail':'Aligning moment from constant 29 mm trail',
           'load_trail':'Aligning moment from load-dependent trail',
           'same_shape':'One lateral shape, vary peak grip only',
           'one_term':'One lateral shape with stiffness correction',
           'tapered':'Stiffness correction tapered to the peak',
           'odd_fy_zero_camber':'Center the zero-camber lateral curve',
           'no_camber':'Remove tire camber effects',
           'even_fy_k':'Same lateral force in drive and braking',
           'odd_fx_k':'Equal longitudinal magnitudes at ±slip'}
    bars=[]
    for tag in sorted(names,key=lambda k:-turns['variants'][k]['max_abs_deg']):
        r=turns['variants'][tag]
        p=r['max_abs_deg']
        bars.append(f'<div class="bar"><span>{names[tag]}</span><div><i style="width:{100*p/5:.4f}%"></i></div><b>{p:.3f}°</b></div>')
        assert p<=5
    add('bars',''.join(bars))
    add('nsolves',len(pd.read_csv(OUT/'turns.csv')))
    add('lsd',f"{turns['variants']['equal_drive']['max_abs_deg']:.2f}")
    add('mz',f"{turns['variants']['no_mz']['max_abs_deg']:.2f}")
    add('sign',f"{turns['variants']['even_fy_k']['max_abs_deg']:.3f}")
    add('minangle',bench['matched_wheel_states']['extended']['within_3_deg'])
    add('timing',' / '.join(f"{r['median']:.2f}" for r in bench['batch_times_us'] if r['relaxation']))
    add('patch',sdk['patch']['version'])
    add('nbench',f"{bench['input_count']:,}")
    add('referrors',''.join(row([n,f"{r['load_rms']:.2f} N",f"{r['transfer_pp']:.3f} pp",f"{r['roll']:.4f}°",f"{r['steering']:.2f}°"])
                             for n,r in [('Base',meta['base']),('Extended',e)]))
    add('stab0',f"{stab['nominal'][0]['current_radius']:.2f}")
    add('stab1',f"{stab['nominal'][0]['older_radius']:.2f}")
    add('beta',f"{shape['lateral']['one_term_coefficient']:.3f}")
    add('yaw',''.join(row([f"{r['Hz']:g} Hz",f"{r['coupled_gain_delta_pct']:+.2f}%",f"{-r['coupled_phase_delta_deg']:+.2f}°"]) for r in meta['yaw']))
    add('worst',f"{meta['brake']['ref_min']:.2f}")
    add('observed',f"{meta['brake']['in_game_min']:.1f}")
    add('rebalanced',f"{meta['brake']['rebalanced_min']:.2f}")
    add('outside',meta['brake']['outside'])
    assert set(re.findall(r'@@(\w+)@@',prompt))==set(replace)
    for k,v in replace.items():
        prompt=prompt.replace('@@'+k+'@@',v)
    out=DIR/'Feasibility.html'
    out.write_text(prompt,encoding='utf-8',newline='\n')
    print(out.name,out.stat().st_size,meta)
if __name__=='__main__':main()
