"""Read the archived AC and BobSim pairs. No new simulation or change to either model."""
from pathlib import Path
import hashlib, json, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
from PIL import Image
out=Path(__file__).resolve().parent
b=out/'data'
switch=b/'correlation.csv'
hashes=json.loads((out/'figure-inputs.json').read_text(encoding='utf8'))
record={}
def sha(p):
    with p.open('rb')as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def checked(rel):
    p=b/rel
    record[rel]=sha(p)
    if record[rel] != hashes[rel]: raise ValueError('Unexpected source: ' + rel)
    return p
def data(rel):
    return pd.read_csv(checked(rel+'.csv'))
ink='#172937'; gray='#465c69';faint='#d4dddf';bg='#fafaf8';ac='#ba450e';bob='#105d78';mute='#758392';light='#e9eeef'
plt.rcParams.update({'font.family':'Segoe UI','text.color':ink,'axes.edgecolor':faint,'axes.labelcolor':gray,
    'xtick.color':gray,'ytick.color':gray,'xtick.labelsize':14,'ytick.labelsize':14,
    'axes.spines.top':False,'axes.spines.left':False,'axes.spines.right':False,
    'axes.unicode_minus':True,'lines.solid_capstyle':'round','axes.facecolor':bg})
def text(x,y,s,size=16,c=ink,w='normal',ha='left'):
    return F.text(x,y,s,fontweight=w,fontsize=size,color=c,ha=ha,va='center')
def line(a,b,y,c=faint,width=1.2,ls='-'):
    F.add_artist(Line2D([a,b],[y,y],color=c,linewidth=width,ls=ls,transform=F.transFigure))
def key(x,y,color,caption,ls='-'):
    line(x,x+.040,y,color,3.7,ls)
    text(x+.052,y,caption,15,color,'bold')
def start(n,title,subtitle,tag):
    global F
    F=plt.figure(figsize=(14,9),dpi=144,facecolor=bg)
    F.add_artist(Rectangle((.044,.935),.012,.033,transform=F.transFigure,color=ac))
    text(.07,.952,'BENJAMIN   /   2027     +     LONGHORN RACING ELECTRIC',13,ac,'bold')
    text(.956,.952,'%02d   /   03       %s'%(n,tag),13,gray,'bold','right')
    text(.044,.881,title,28,ink,'bold')
    text(.045,.822,subtitle,16,gray)
    line(.045,.955,.776)
def axbox(box):
    a=F.add_axes(box);a.set_axisbelow(True)
    a.grid(axis='y',color=faint,lw=1.1)
    a.tick_params(axis='both',which='both',length=0,pad=8)
    return a
def bottom(a,b):
    line(.045,.955,.136)
    text(.045,.095,a,14.8,ink,'bold')
    text(.045,.048,b,13.6,gray)
def done(name):
    F.canvas.draw()
    for t in F.texts:
        bb=t.get_window_extent()
        assert bb.x0>0 and bb.x1<F.bbox.width and bb.y0>0 and bb.y1<F.bbox.height, t.get_text()
    path=out/(name+'.png')
    F.savefig(path,facecolor=bg,dpi=144,metadata={'Title':name,'Software':'LHRe · Recorded telemetry'})
    plt.close(F)
    with Image.open(path)as img:
        assert img.size==(2016,1296)
        img.thumbnail((1008,648));img.save(out/(name+'-check.png'))
    print(name,sha(path))
def compare(a,x,y0,y1):
    a.plot(x,y0,color=bob,lw=3.3)
    a.plot(x,y1,color=ac,lw=2.65,ls=(0,(5,3)))

def slalom():
    t=data('telemetry/slalom').query('scored==1')
    ts=t.time_s.values
    assert len(t)==751 and np.allclose(ts,np.arange(751)*.006)
    base=t.bob_yaw_dps.values;on=t.ac_yaw_dps.values
    with np.load(checked('ac/off_slalom.npz'),allow_pickle=False)as z:
        i=int(z['pre']);v=z['x'][i:i+2*len(t)-1:2].astype(float)
        off=np.degrees(np.sum(v[:,22:25]*v[:,[35,29,32]],axis=1))
        assert np.all(v[:,38]==0)
    with np.load(checked('ac/slalom.npz'),allow_pickle=False)as z:
        i=int(z['pre']);u=z['x'][i:i+2*len(t)-1:2].astype(float)
        assert np.all(u[:,38]==1)and np.allclose(u[:,4:7],v[:,4:7],rtol=0,atol=1e-6)
    rms=lambda a:np.sqrt(np.mean((a-base)**2))
    score=pd.read_csv(switch);record['switch_summary']=sha(switch)
    assert len(score)==15 and sum(score.on_minus_off_yaw_rms_deg_s<0)==15 and sum(score.on_minus_off_wheel_load_rms_N<0)==5
    ss=score[score.case.eq('slalom')].iloc[0]
    assert abs(rms(on)-ss.on_yaw_rms_deg_s)<1e-6 and abs(rms(off)-ss.off_yaw_rms_deg_s)<1e-6
    start(1,'The slalom shows where calibration helps','16 m/s entry    •    ±14° at the steering wheel    •    0.78 Hz    •    Same driver inputs in both simulations','SLALOM')
    text(.045,.732,'Yaw rate  (°/s)',17,ink,'bold')
    key(.43,.731,bob,'BobSim');key(.648,.731,ac,'AC with correlation','--')
    a=axbox([.091,.488,.858,.204])
    compare(a,ts,base,on);a.set(xlim=(0,4.5),ylim=(-35,35),yticks=[-30,-15,0,15,30],xticks=np.arange(0,4.51,.5))
    a.tick_params(labelbottom=False)
    text(.045,.439,'AC minus BobSim  (°/s)',17,ink,'bold')
    key(.43,.437,mute,'Switch off');key(.648,.437,ac,'Switch on')
    a=axbox([.091,.235,.858,.162])
    a.axhline(0,color=gray,lw=1)
    a.plot(ts,off-base,color=mute,lw=2.75)
    a.plot(ts,on-base,color=ac,lw=2.75)
    a.set(xlim=(0,4.5),ylim=(-3.55,3.1),xticks=np.arange(0,4.51,.5),yticks=[-3,-1.5,0,1.5,3])
    a.yaxis.set_major_formatter(ticker.StrMethodFormatter('{x:g}'))
    text(.52,.163,'Time  (s)',14,gray,'bold','center')
    bottom('Yaw-rate RMS error fell from %.3f°/s to %.3f°/s with correlation enabled.'%(rms(off),rms(on)),
        'The switch reduced yaw error in all 15 paired tests. Wheel-load error fell in 5 of 15. These include calibration runs.')
    done('01-Slalom')

def corner():
    df=data('results/steady')
    z=data('results/limits')
    assert len(df)==288 and len(z)==12 and (z.min_Fz_N<197).all()
    zz=z.pivot(index=['v','side'],columns='model',values='peak_g')
    gap=zz.AC-zz.BobSim
    assert round(gap.min(),3)==.017 and round(gap.max(),3)==.021
    reserve=data('results/limit_reserve')
    assert len(reserve)==12 and reserve.front_pct_peak.min()>99.6 and reserve.rear_pct_peak.max()<84.2
    start(2,'Both models run out of front grip first','Steady turns at 16 m/s    •    18° to 49° of handwheel angle shown    •    No aero    •    AC correlation on','CORNERING')
    text(.045,.728,'Lateral acceleration  (g)',17,ink,'bold');key(.545,.726,bob,'BobSim');key(.766,.726,ac,'AC','--')
    for j,side in enumerate([1,-1]):
        left=.087+j*.461
        a=axbox([left,.315,.395,.320])
        text(left,.665,['Left turn','Right turn'][j],16,gray,'bold')
        x=df[df.v.eq(16)&df.side.eq(side)].copy()
        x['lock']=x.h.abs()
        x=x[x.lock>=18].sort_values('lock')
        curves=x.pivot(index='lock',columns='model',values='lat_g').abs()
        compare(a,curves.index,curves.BobSim,curves.AC)
        for model,color in [('BobSim',bob),('AC',ac)]:
            vmax=curves[model].max();peak=curves[model].idxmax()
            check=z[(z.v==16)&(z.model==model)&(z.side==side)].iloc[0]
            assert abs(check.peak_g-vmax)<1e-6 and check.hand_abs_deg==peak
            a.scatter(peak,vmax,s=100,ec=bg,lw=1.3,fc=color,zorder=5)
        a.set(xlim=(17.5,49.75),xticks=[18,24,30,36,42,48],ylim=(.965,1.316),yticks=[1.,1.1,1.2,1.3])
        a.yaxis.set_major_formatter(ticker.FormatStrFormatter('%.1f'))
        text(left+.1975,.241,'Handwheel angle  (°)',14.5,gray,'bold','center')
        text(left+.1975,.184,'Peak     %.3f g   /   %.3f g'%(curves.BobSim.max(),curves.AC.max()),16,ink,'bold','center')
    bottom('AC peaks 0.017–0.021 g higher across six sweeps at 10, 16 and 22 m/s. More steering then widens the turn.',
        'Peaks list BobSim first and AC second. At each peak, a tire carried less than the 197 N lower bound of the R20 fit.')
    done('02-Steady-turns')

def power():
    q=data('telemetry/drive36_L').query('scored==1 and time_s>=1.92').copy()
    t=q.time_s.to_numpy()-1.92
    assert abs(t[-1]-1.02)<1e-6
    j=np.argmin(abs(t-.966));assert abs(t[j]-.966)<1e-7
    state=q.iloc[j];assert abs(state.bob_beta_deg+5.859)<.001 and abs(state.ac_beta_deg+2.734)<.001
    assert abs(state.ac_rear_Fz_N-state.bob_rear_Fz_N-74.42)<.05 and abs(state.ac_torque_Nm-state.bob_torque_Nm)<.5
    assert abs(state.bob_RL_kappa-.217)<.001 and abs(state.ac_RL_kappa-.098)<.001
    pairs=data('results/rotation_pairs').query('side==-1 and both_timed==1')
    assert len(pairs)==6 and pairs.delay_ms.min()==93 and pairs.delay_ms.max()==219
    assert abs(q.bob_hand_deg-18).max()<.01 and abs(q.ac_hand_deg-18).max()<.01
    start(3,'BobSim rotates sooner under power','Handwheel held 18° left    •    Throttle ramps from 4.8% to 36% in 0.36 s    •    No aero','CORNER EXIT')
    text(.045,.73,'Outward body sideslip  (°)',17,ink,'bold')
    key(.454,.73,bob,'BobSim');key(.646,.73,ac,'AC','--')
    text(.94,.730,'At 0.966 s',15,gray,'bold','right')
    for i,(col,sign,ylim,yticks)in enumerate([('beta_deg',-1,(0,7.1),[0,2,4,6]),('rear_Fz_N',1,(1300,1610),[1300,1400,1500,1600])]):
        y=[.489,.234][i]
        if i:text(.045,.443,'Total rear tire load  (N)',17,ink,'bold')
        a=axbox([.106,y,.677,.202 if not i else .162])
        vals=[q[m+'_'+col].values*sign for m in ['bob','ac']]
        a.axvspan(0,.36,color=light,zorder=-2)
        a.axvline(.966,color=gray,ls=':',lw=1.6)
        compare(a,t,*vals)
        a.set(xlim=(0,1.02),ylim=ylim,xticks=np.arange(0,1.01,.2),yticks=yticks)
        if i==0:
            a.tick_params(labelbottom=False)
            a.text(.18,6.2,'Pedal ramp',ha='center',fontsize=13,color=gray)
        for k,(vals0,color) in enumerate(zip(vals,[bob,ac])):
            v=vals0[j]
            a.scatter(.966,v,s=98,zorder=5,fc=color,ec=bg,lw=1.4)
            text(.941,[[.631,.552],[.281,.361]][i][k],('%.2f°'%v if not i else '{:,.0f} N'.format(v)),22,color,'bold','right')
    text(.448,.163,'Time from throttle pickup  (s)',14,gray,'bold','center')
    bottom('At 0.966 s, AC carries 74 N more rear load. Inside rear slip is 9.8% in AC and 21.7% in BobSim.',
        'The inside front falls below 197 N in both models. This fixed-steering test was separate from the Michigan runs.')
    done('03-Power-exit')
if __name__=='__main__':
    slalom();corner();power()
    if record != hashes: raise ValueError('Figure inputs changed')
