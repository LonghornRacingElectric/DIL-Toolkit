"""Build the comparison figure from the checked-in telemetry using Matplotlib."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

root = Path(__file__).resolve().parent
read = lambda name: pd.read_csv(root / (name + ".csv"))
tr, h, rack, wheel = map(read, ("handling-traces", "handling", "rack-traces", "wheel-traces"))
navy, amber, blue, mid = "#162F41", "#B64B16", "#006F77", "#617585"
dark, line, paper = "#142838", "#D8DFE0", "#FAFAF7"
mpl.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"text.color":dark,
    "axes.labelcolor":mid,"xtick.color":mid,"ytick.color":mid,"axes.axisbelow":True,
    "axes.spines.top":False,"axes.spines.right":False,"axes.spines.left":False,
    "axes.edgecolor":line, "axes.linewidth":.9,"xtick.major.size":0,"ytick.major.size":0})
fig = plt.figure(figsize=(14.4,10), facecolor=paper)
fig.text(.058,.951,"LHRe     /     VEHICLE DYNAMICS                                         2027      •      ASSETTO CORSA      /      v1.1.0",color=blue,fontsize=11,weight="bold")
fig.text(.057,.894,"Steering feel and recovery under power",fontsize=26,weight="bold")
fig.text(.058,.854,"Live AC physics on the dynamics pad. The updated car uses mirrored R20 tires, progressive throttle and wingless body drag.",size=11.2,color=mid)
def panel(x,y,n,title,explanation,unit):
    a = fig.add_axes((x,y,.392,.212),facecolor=paper)
    a.grid(axis="y",color=line,linewidth=.75)
    a.tick_params(pad=7)
    fig.text(x-.012,y+.276,n,color=amber,weight="bold",fontsize=11)
    fig.text(x+.018,y+.275,title,weight="bold",fontsize=14.4)
    fig.text(x-.012,y+.243,explanation,color=mid,fontsize=10.2)
    a.set_ylabel(unit,labelpad=8)
    return a
def legend(a,n=2,loc="upper left",size=9.0):
    a.legend(ncol=n,loc=loc,frameon=True,facecolor=paper,edgecolor="none",framealpha=.94,
             handlelength=1.9,handletextpad=.6,columnspacing=1.1,fontsize=size)
def curve(a,x,y,c,label,style="-",lw=2.2):
    a.plot(x,y,color=c,label=label,ls=style,lw=lw,solid_capstyle="round")
a=panel(.088,.538,"01","Yaw after a 32% throttle pickup","59 km/h entry, 18° steering held for 1.56 s, then lift and center.","Yaw rate magnitude  (°/s)")
for build,mode,c,ls,label in [("original","ON",amber,"-","Old ON"),("original","OFF",mid,"--","Old OFF"),
                             ("v1.1.0","ON",blue,"-","New ON"),("v1.1.0","OFF",navy,":","New OFF")]:
    q=tr[tr.run_id==f"{build}/{mode}/pickup32/negative"]
    curve(a,q.t_s,abs(q.yaw_dps),c,label,ls,2.3 if mode=="ON" else 1.9)
a.axvspan(1.56,1.78,fc=mid,alpha=.14)
a.text(1.49,177,"Release",ha="right",color=mid,fontsize=9.2)
a.set(xlim=(-.14,3.05),ylim=(-7,235),xticks=[0,.5,1,1.5,2,2.5,3],xlabel="Time from throttle pickup  (s)")
legend(a)
a=panel(.56,.538,"02","Breakaway is still possible","New cars at 59 km/h. Each point uses the larger of the two turns.","Peak sideslip before release  (°)")
for mode,c,marker in [("ON",blue,"o"),("OFF",navy,"s")]:
    q=h[(h["mode"]==mode)&(h.build=="v1.1.0")&h.test.str.startswith("pickup")]
    y=q.groupby("target_pedal").peak_sideslip_to_release_deg.max()
    a.plot(y.index*100,y,color=c,label="New "+mode,marker=marker,lw=2.1,ms=6,
           mfc=c if mode=="ON" else paper,mec=c,ls="-" if mode=="ON" else "--")
a.set(xlim=(30,52),xticks=[32,36,40,45,50],ylim=(-2,56),xlabel="Accelerator pedal travel  (%)")
a.text(31.1,32,"At 32% pedal, peak motor torque\nfell from 67.5 to 33.9 N·m.",color=mid,fontsize=10,bbox=dict(fc=paper, ec="none", pad=2))
legend(a)
a=panel(.088,.178,"03","What reaches the steering rack","Same chassis, gain and steering sweep. Only FFB routing changes.","AC steering output  (% of full scale)")
for source,color,lab in [("reference",mid,"Native feedback"),("R20",blue,"R20 feedback")]:
    q=rack[rack.feedback==source]
    curve(a,q.t_s,100*q.ffb,color,lab)
a.axhline(0,color=mid,lw=.7,alpha=.5)
a.set(xlim=(0,6.2),ylim=(-61,84),yticks=[-50,-25,0,25,50],xlabel="Time through ±64° steering sweep  (s)")
legend(a)
a=panel(.56,.178,"04","What slows the car on lift","Zero gas and brake. Each run starts near 92 km/h on level ground.","Speed lost  (km/h)")
for ident,c,ls,lab in [("original-ON-coast",mid,"--","Old car"),("RR only-ON-coast",navy,":","Rolling only"),
                        ("drag only-ON-coast",amber,"-","Body only"),("v1.1.0-ON-coast",blue,"-","Both")]:
    q=wheel[(wheel.run_id==ident)&(wheel.phase=="coast")]
    curve(a,q.t_s-q.t_s.iloc[0],q.kmh.iloc[0]-q.kmh,c,lab,ls)
a.set(xlim=(0,7.2),ylim=(-1,24),xticks=range(8),xlabel="Time coasting  (s)")
legend(a)
fig.add_artist(plt.Line2D([.057,.948],[.094,.094],transform=fig.transFigure,color=line,lw=1))
fig.text(.058,.061,"Equal pedal travel requests different torque. These AC tests do not establish physical 2027 grip limits or wheelbase torque.",fontsize=10.3,color=dark)
fig.text(.058,.035,"Both configurations use the custom R20 model. The 50% test leaves the measured tire range. Extreme spin angles are illustrative.",fontsize=9.9,color=mid)
fig.savefig(root/"comparison.png",dpi=160,facecolor=paper)
