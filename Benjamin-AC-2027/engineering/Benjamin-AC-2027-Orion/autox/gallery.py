"""Prepare an offline switchable lap player and quantitative exit comparison."""
from survey import *
import json,csv,sys,re
COLUMNS=('kmh','rpm','steering_deg','throttle_pct','brake_pct','lateral_g','longitudinal_g','yaw_dps',
         'beta_left_deg','rl_pct','rr_pct','front_slip_deg','rear_slip_deg','rl_load_N','rr_load_N',
         'front_left_pct','front_right_pct','motor_Nm','progress_m','fl_load_N','fr_load_N','fl_rad_s','fr_rad_s','max_abs_slip_deg')
def rows(q):
    return np.column_stack([q[c] for c in COLUMNS]).round(3).tolist()
def read(k):return np.genfromtxt(REPORTS/(k+'.csv'),delimiter=',',names=True)
def js(o):return json.dumps(o,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def load(k):return json.loads((REPORTS/(k+'.json')).read_text())
def build():
    report=load('full-runs')
    cams={'cockpit':read('cockpit'),'chase':read('chase'),'exterior':read('exterior'),'exit':read('exit')}
    series={k:rows(x) for k,x in cams.items()}
    q=cams['cockpit']
    x=local(np.c_[q['x_m'],q['z_m']])
    # The course diagram uses the scale of the recorded horizontal coordinates.
    x=np.round((x-x.min(0))*1000/np.ptp(x[:,0])+[14,13],2)
    s=q['progress_m']
    grid=np.arange(0,1175)
    route=np.column_stack([np.interp(grid,s,x[:,j]) for j in [0,1]]).round(2).tolist()
    gates={k:[round(v+.8,4)for v in (d['passed_gates']['AB_START'],d['passed_gates']['AB_FINISH'])] for k,d in report['takes'].items()}
    info=report['takes']['cockpit']
    assert all(np.diff(q['video_s'])>0)
    highlight=np.loadtxt(REPORTS/'limit-timeline.csv',delimiter=',',skiprows=1,usecols=2,dtype=np.int32)
    from limit import hud_frame
    starts={c['start_frame']for c in load('limit')['cuts']}
    overlay=[hud_frame(int(j),int(j)if j in starts else -1)for j in highlight]
    data=dict(highlights=highlight.tolist(),highlightHud=overlay,table=series,route=route,gate=gates,segments=info['gate_marker_m'],duration=report['view_duration_s'],
        exitFrames=read('exit-timeline')['part'].astype(int).tolist(),exitTime=read('exit-timeline')['launch_s'].round(4).tolist())
    template=(HERE/'player.html').read_text(encoding='utf8')
    page=template.replace('@@DATA@@',js(data))
    assert '@@' not in page and 'https://' not in page
    targets=set(re.findall(r'Benjamin-[A-Za-z0-9-]+\.(?:jpg|mp4)',page))
    for path in targets:assert (MEDIA/path).exists(),path
    (MEDIA/'index.html').write_text(page,encoding='utf8',newline='\n')
    print('Wrote offline viewer with',len(targets),'media files and',len(page),'characters')
if __name__=='__main__':build()
