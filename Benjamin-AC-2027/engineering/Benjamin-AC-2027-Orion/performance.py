"""Render pilot-facing results from measured AC frame times. No VR projection."""
from benchmark import *
from matplotlib import pyplot as plt
from matplotlib.ticker import FixedLocator,FixedFormatter,NullLocator
import matplotlib
import math

CONDITIONS=[(1440,8,'cockpit'),(1440,8,'moving'),(2160,2,'cockpit'),(2160,4,'cockpit'),(2160,8,'cockpit')]
NAMES=['1440p   /   8×    ·    pits','1440p   /   8×    ·    driving','4K   /   2×    ·    pits','4K   /   4×    ·    pits','4K   /   8×    ·    pits']
COLORS=['#37566D','#BC4900','#157D77']
TITLES=['Earlier build','New build','Lighter trial']


def summarize(data,rows):
    out=HERE/'media'
    def group(r):return (r['height'],r['MSAA'],r['view'])
    table=[]
    figure=plt.figure(figsize=(12.6,7),dpi=160,facecolor='#fafaf8')
    ax=figure.add_axes([.265,.235,.69,.565])
    foreground='#1A2B36'
    ax.set_facecolor('#fafaf8')
    ax.set_xscale('log')
    ax.set_xlim(1,108)
    ax.set_ylim(4.58,-.52)
    ax.axvspan(1000/90,108,color='#EEEDE7',zorder=0)
    ax.axvline(1000/90,color='#776846',linewidth=1.5,linestyle=(0,(4,3)))
    ax.text(1000/90,-.63,'90 Hz  /  11.1 ms',ha='center',color='#776846',weight='bold',fontsize=10)
    for k,cond in enumerate(CONDITIONS):
        if k>0:ax.axhline(k-.5,c='#d7dedc',lw=.9)
        ax.text(-.04,k,NAMES[k],transform=ax.get_yaxis_transform(),fontsize=12,va='center',ha='right',color=foreground,weight='medium')
        selected=[r for r in rows if group(r)==cond]
        for j,model in enumerate(LABELS.values()):
            r=next((r for r in selected if r['model']==model),None)
            if r is None:continue
            y=k+(-.145 if len(selected)==2 else -.26)+(.29 if len(selected)==2 else .26)*j
            rates=[d['mean_ms']for d in data if group(d)==cond and d['model']==model]
            ax.plot([min(rates),max(rates)],[y,y],c=COLORS[j],lw=2,zorder=3)
            ax.scatter(rates,[y]*len(rates),s=24,facecolor='#fafaf8',edgecolor=COLORS[j],linewidth=1.4,zorder=4)
            ax.scatter([r['mean_ms']],[y],s=39,color=COLORS[j],zorder=5)
            label_pos=max(rates)*1.067
            if 8.2<label_pos<11.8:label_pos=11.8
            ax.text(label_pos,y,('%.2f'%r['mean_ms']),color=COLORS[j],va='center',ha='left',fontsize=10.6,weight='bold')
            table.append('| %s | %s | %s | %.2f | %.2f | %d / %d |'%(
                 NAMES[k].replace('   ',' ').replace('  ',' ').replace(' · ',' '),TITLES[j],r['n_runs'],r['mean_ms'],r['worst_p99_ms'],r['n_over'],r['n_frames']))
    for side in ax.spines.values():side.set_visible(False)
    ax.set_yticks([])
    ticks=[1,2,3,5,10,20,30,50,100]
    ax.xaxis.set_major_locator(FixedLocator(ticks));ax.xaxis.set_major_formatter(FixedFormatter([str(i) for i in ticks]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.tick_params(axis='x',length=0,pad=6,labelcolor='#4B5C65',labelsize=10)
    ax.grid(visible=True,axis='x',color='#dde3e2',alpha=.8,linewidth=.7)
    ax.set_xlabel('Milliseconds per frame   /   logarithmic scale   /   lower is faster',labelpad=8,color=foreground,fontsize=11)
    figure.text(.05,.931,'Benjamin 2027   /   Assetto Corsa cockpit frame times',color=foreground,weight='bold',size=20)
    figure.text(.05,.886,'RTX 5070   •   single car   •   desktop rendering   •   headset timing remains untested',color='#51636c',size=12)
    for j,c in enumerate(COLORS):
        figure.text(.05+.17*j,.11,'●  '+TITLES[j],color=c,weight='bold',fontsize=11)
    figure.text(.05,.057,'Filled dots show the mean. The line spans the individual runs. Pit tests used Magione. Driving tests used the LHRe pad.',
         fontsize=10.2,color='#445965')
    figure.savefig(out/'frame-times.png',facecolor=figure.get_facecolor(),dpi=160)
    plt.close(figure)
    sample=[r for r in data if r['view']!='threequarter']
    doc="""# Benjamin in Assetto Corsa

**Keep the detailed car and start the headset test at 2× MSAA.** At 1440p the two Benjamin builds had similar frame times. At 4K both slowed down sharply as MSAA increased. Check the actual compositor timing before increasing resolution or antialiasing. The tests left the saved Oculus settings unchanged.

![Desktop frame time comparison](../media/frame-times.png)

## Cockpit results

Each mean gives the same weight to each run. The 99th percentile column gives the highest run value for that condition. The last column counts frame intervals longer than 1/90 second.

| Desktop resolution and MSAA | Build | Runs | Mean, ms | Worst p99, ms | Over 11.11 ms / frames |
|---|---|---:|---:|---:|---:|
""" + '\n'.join(table) + """

## What the test covered

- The earlier car is the original Benjamin 2027 R20 package with its earlier body and dashboard audio. The new package uses the adapted Orion model and a dedicated CSP sound app. The lighter trial keeps the detailed steering wheel and dash with a 32,438-triangle near model. Both of the new variants use AC’s native tire shader.
- AC ran in 64-bit mode with CSP 0.2.11 build 3465. Single-car offline practice used the same car ID, skin and dynamics. The camera position changed to fit the new cockpit. This comparison includes both the visual and audio changes.
- The benchmark used the saved graphics quality settings with a windowed desktop camera, the test resolution and the stated MSAA. Vsync and the FPS cap were off. Mirrors were 512, shadows 2048, world detail 5 and postprocessing quality 3. See the [test profiles](settings/). The benchmark used a silent in-game master. The audio app remained active. Separate driving tests verified audible playback.
- Stationary runs captured 9 seconds per view after warmup. The open pad driving test used a straight acceleration to about 140 km/h, then lift, braking and stop. No steering corrections were commanded. At 1440p the starting order was new, earlier, earlier, new while driving and the reverse in the pits. At 4K and 2× the order was earlier, new, lighter, lighter, new, earlier. At 4× the order was new, lighter, earlier, earlier, lighter, new.
- The AC test app recorded update intervals and frame count. Elapsed wall time independently checks average FPS. These intervals include application and rendering time. They exclude headset transport, stereo rendering, tracking and compositor timing. A single car, an empty track and the fixed test weather limit how far the results transfer.
- The GPU was already using %.1f to %.1f GiB of its %.1f GiB before these runs. The sampled GPU numbers are snapshots outside the timing windows. Memory pressure could explain part of the spread. They do not establish a specific bottleneck. With only one run per car at 4K and 8×, use that comparison as a stress check.
- At 4K and 4× the installed car averaged 29.30 ms against 21.80 ms for the earlier car. The reduced model saved about 0.96 ms per frame compared with the installed model. In the first new and reduced pair AC used about 403 MiB of shared GPU memory. In the second pair this fell to about 307 MiB and both ran faster. These are process samples taken shortly before timing. The small sample and changes in memory use limit conclusions about the cause of the gap.
- At 4K and 2× the installed car averaged 4.27 ms against 5.57 ms for the reduced version. The two installed runs ranged from 3.02 to 5.52 ms. That spread exceeds the difference between the means. The comparison supports keeping the more detailed cockpit and front suspension for now.

[Per-run results](timing_runs.csv) · [Grouped summary](timing_summary.csv) · [Frame CSVs](frames.zip) · [Tested hashes](benchmark_builds.json)
"""%(min(r['vram_before_mib']for r in sample)/1024,max(r['vram_before_mib']for r in sample)/1024,sample[0]['vram_total_mib']/1024)
    put(REPORTS/'performance.md',doc)

if __name__=='__main__':
    data=collect()
    summarize(data,aggregate(data))
