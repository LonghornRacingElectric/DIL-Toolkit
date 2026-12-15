"""Retain clean cameras, paired telemetry, and a shared cockpit / chase presentation."""
from footage import *
from exit_review import font,text,line,INK,MUTE,BG,LIT,HOT,WARN,TILE,Image,ImageDraw,steer
import csv
def rows(u,t):
    q=u.q
    columns=dict(kmh=q['kmh'],rpm=q['rpm'],steering_deg=q['steer_deg'],throttle_pct=q['gas']*100,brake_pct=q['brake']*100,
       lateral_g=u.ay,longitudinal_g=u.ax,yaw_dps=np.degrees(u.yaw),beta_left_deg=-u.body,rl_pct=u.k[:,0]*100,rr_pct=u.k[:,1]*100,
       front_slip_deg=u.af,rear_slip_deg=u.ar,rl_load_N=u.fz[:,2],rr_load_N=u.fz[:,3],
       front_left_pct=q['fl_kappa']*100,front_right_pct=q['fr_kappa']*100,motor_Nm=q['motor_Nm'],
       progress_m=u.s,x_m=q['x'],z_m=q['z'],min_cone_margin_m=u.safe,fl_load_N=u.fz[:,0],fr_load_N=u.fz[:,1],
       rl_rad_s=u.w[:,0],rr_rad_s=u.w[:,1],fl_rad_s=q['fl_omega'],fr_rad_s=q['fr_omega'],
       front_left_alpha_deg=u.alpha[:,0],front_right_alpha_deg=u.alpha[:,1],rear_left_alpha_deg=u.alpha[:,2],rear_right_alpha_deg=u.alpha[:,3],
       on_course_m=u.s-u.run['markers'][0],max_abs_slip_deg=np.max(abs(u.alpha),1))
    return {k:np.interp(t,u.t,a)for k,a in columns.items()}
def table(dest,values):
    np.savetxt(REPORTS/dest,np.column_stack(list(values.values())),fmt='%.6f',delimiter=',',comments='',header=','.join(values))
def cameras(names):
    a={k:Clip(v)for k,v in zip(('cockpit','chase','exterior'),names,strict=True)}
    assert [d.opt['view'] for d in a.values()]==['cockpit','follow','angles']
    return a
def targets(takes):
    n=round((takes['cockpit'].gates['AB_FINISH']+.47+.8)*60)
    t=np.arange(n)/60-.8
    return n,t
def stats(takes):
    n,t=targets(takes)
    alignment={}
    data={}
    for k,u in takes.items():
        assert u.run['result']=='complete'
        metrics=u.stats(False)
        assert metrics['flagged_objects']==metrics['off']==0
        assert metrics['max_collision']==0 and metrics['min_grip']==1.
        assert np.min(u.q['matching'])==1 and np.max(abs(u.q['paired']))==0 and np.max(abs(u.q['practice']))==0
        assert np.all(np.diff(u.t)>0)
        f=u.portion(-.8,n)
        q=u.q;v=u.v;dt=np.gradient(u.t)
        def duration(mask):return number(np.sum(dt[mask&u.inrun]))
        kf=series(u.q,'fl_kappa fr_kappa')
        spinning=np.max(u.k,axis=1)>.25
        locked=abs(series(q,'fl_omega fr_omega'))<=.5
        native=abs(series(q,'fl_omega_native fr_omega_native'))<=.5
        outside=((locked[:,0] & (u.ay>0)) | (locked[:,1] & (u.ay<0))) & (v>6.)
        metrics.update(front_near_stop_s=duration(locked.any(axis=1)&(v>6.)),front_native_near_stop_s=duration(native.any(axis=1)&(v>6.)),
            outside_front_near_stop_s=duration(outside),front_beyond_braking_fit_s=duration(kf.min(axis=1)<-.35),
            rear_beyond_drive_fit_s=duration(spinning),both_above_drive_fit_s=duration(u.k.min(axis=1)>.25),min_load_N=number(u.fz[u.inrun].min()),
            load_outside_fit_s=duration((u.fz.min(axis=1)<197)|(u.fz.max(axis=1)>1207)),
            peak_alpha_above_fit_s=duration((abs(u.alpha)>.2138028333693*180/np.pi).any(axis=1)),
            above_one_g_power_s=duration((abs(u.ay)>1)&(q['gas']>.19)&(u.ax>.16)),
            max_brake_lock_kmh=number(u.q['kmh'][locked.any(axis=1)&u.inrun].max(initial=0)),
            slowest_kmh=number(q['kmh'][u.inrun].min()),entry_kmh=number(np.interp(u.gates['AB_START'],u.t,q['kmh'])),
            gate_marker_m=compact(u.run['markers']),configured=u.opt,clocks=u.clocks())
        ix=np.where(u.inrun)[0]
        wo=(q['gas']>.19)&(u.ax>.16)&(abs(u.ay)>.6)&u.inrun
        amounts={'inside_spin':u.k.max(1),'loaded_exit':np.where(wo,u.outward,-999.),'lateral':abs(u.ay),
                 'rear_angle':np.where(wo,u.ar,-999.),'front_angle':u.af,'peak_drive':u.ax}
        metrics['events']={}
        series1=rows(u,u.t)
        for key,arr in amounts.items():
            j=ix[np.argmax(arr[ix])]
            metrics['events'][key]=dict(video_s=number(u.t[j]+.8),launch_s=number(u.t[j]),**{c:number(val[j])for c,val in series1.items()})
        table(k+'.csv',dict(video_s=t+.8,launch_s=t,**rows(u,t)))
        data[k]=metrics
        g=takes['cockpit']
        def sub(v):return np.interp(t,u.t,u.q[v])-np.interp(t,g.t,g.q[v])
        dist=np.hypot(sub('x'),sub('z'))
        alignment[k]=dict(p95_position_m=number(np.percentile(dist,95)),max_position_m=number(dist.max()),
            speed_max_kmh=number(np.max(abs(sub('kmh')))),yaw_rate_max_dps=number(np.rad2deg(abs(sub('yaw_rad_s')).max())),
            steering_max_deg=number(abs(sub('steer_deg')).max()),time_gap_s=number(u.tm-g.tm))
        print(k,u.name,'time %.5f, lateral %.3fG, clearance %.3fm'%(u.tm,metrics['peak_lateral_g'],metrics['min_cone_wide_m']),alignment[k],flush=True)
    dump(REPORTS/'full-runs.json',dict(view_duration_s=n/60,alignment=alignment,takes=data))
    return data

def pairdata(calm,hard,follow):
    for case in (calm,hard,follow):
        case.check()
    controls=np.arange(202)/100+4.28
    for u,k in ((calm,'gentle'),(hard,'hard')):
        table(k+'.csv',dict(launch_s=controls,from_split_s=controls-5.39,**rows(u,controls)))
    t=readcsv(REPORTS/'exit-timeline.csv')
    times=t['launch_s']
    values=rows(hard,times)
    other=rows(follow,times)
    for key,v in values.items():
        v[t['part']==0]=other[key][t['part']==0]
    table('exit.csv',dict(video_s=t['video_s'],launch_s=times,**values))
def duo_video(takes):
    n,t=targets(takes)
    base=MEDIA/'Benjamin-cockpit.mp4';inset=MEDIA/'Benjamin-chase.mp4'
    for f in (base,inset):
        with av.open(str(f))as c:
            assert c.streams.video[0].frames==n
    dest=TEMP/'Benjamin-both.mp4'
    layers=('[0:v]scale=1920:1080:flags=lanczos:in_range=tv:out_range=tv[main];'
            '[1:v]scale=576:324:flags=lanczos:in_range=tv:out_range=tv,pad=iw+6:ih+6:4:4:color=0x15191b[rear];'
            '[main][rear]overlay=W-w-22:22:shortest=1[pair];'
            '[2:v]format=yuva420p[meter];[pair][meter]overlay=22:22:shortest=1[out]')
    opts=video_args(False,16)
    del opts[opts.index('-c:a'):opts.index('-movflags')]
    cmd=[FFMPEG,'-y','-loglevel','error','-nostdin','-threads','5','-i',str(base),'-threads','5','-i',str(inset),
        '-f','rawvideo','-s:v','496x252','-pix_fmt','rgba','-r','60','-i','pipe:0','-filter_complex_threads','7','-filter_complex',layers,
        '-map','[out]','-map','0:a','-c:a','copy',*opts,'-metadata','title=Benjamin | Michigan AutoX | Cockpit and chase with telemetry',
        '-metadata','artist=Longhorn Racing Electric','-metadata','comment=Matched solo AC runs. The cockpit supplies sound and telemetry.',str(dest)]
    src=takes['cockpit']
    vals=rows(src,t)
    a,b=src.gates['AB_START'],src.gates['AB_FINISH']
    with (TEMP/'pair-encode.log').open('wb') as log:
        job=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for j,x in enumerate(t):
                if j%2==0 or j==n-1:
                    pix=dials({k:v[j]for k,v in vals.items()},x,a,b).tobytes()
                job.stdin.write(pix)
        finally:
            job.stdin.close()
            result=job.wait(timeout=240)
            if result:raise RuntimeError((TEMP/'pair-encode.log').read_text()[-1300:])
    info=place(dest,n,False)
    dump(REPORTS/'both.json',dict(video=info,caption='Two separate practices synchronized to launch. Cockpit sound and telemetry.'))
    print('combined',info,flush=True)
def dials(v,t,a,b):
    img=Image.new('RGBA',(496,252),(0,0,0,0));d=ImageDraw.Draw(img)
    d.rounded_rectangle((0,0,495,251),radius=14,fill=(12,17,22,222))
    text(d,21,34,'BENJAMIN  27',26,HOT,'bold')
    seconds=min(b-a,max(0,t-a))
    clock='%d:%05.2f'%(int(seconds/60),seconds%60)
    text(d,473,34,'GRID' if t<a else clock,31,INK if t<b else LIT,'num','rm')
    for j,(key,label,clr) in enumerate([('throttle_pct','Throttle',LIT),('brake_pct','Brake',HOT)]):
        y=80+39*j;text(d,21,y,label,22,MUTE,'semi')
        line(d,131,y-4,255,max(0,v[key]*.01),clr)
        text(d,474,y,'%.0f%%'%v[key],24,INK,'num','rm')
    d.line((21,149,474,149),fill=(110,114,115,180),width=1)
    for x,label,k in [(21,'Lateral','lateral_g'),(177,'RL slip','rl_pct'),(342,'RR slip','rr_pct')]:
        text(d,x,176,label,20,MUTE,'semi')
        value=v[k]
        string='%.2f g'%abs(value) if k=='lateral_g' else '%.1f%%'%value
        text(d,x,216,string.replace('-0.0%','0.0%'),32,WARN if value>25 else INK,'num')
    return img

if __name__=='__main__':
    takes=cameras(sys.argv[1:4])
    stats(takes)
    n,t=targets(takes)
    if '--masters' in sys.argv:
        for k,u in takes.items():full(u,-.8,n,k,k.title())
    if '--duo' in sys.argv:duo_video(takes)
    if '--ab' in sys.argv:
        from exit_review import cases
        pairdata(*cases())
