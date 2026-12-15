"""Repeat the same 320 ms intervention while changing only the throttle ceiling."""
from exit_review import *
from render import rows,table
import csv
INPUTS=['lowSky01','step30','step36','step42','step48','highSky01']
LEVELS=[18,30,36,42,48,100]
COLORS=['#7ce0ce','#9cd8cb','#dadaaa','#ffd084','#ffab64','#ff854a']
AT=5.39
OFF=5.71
def captures():
    clips=[Clip(name)for name in INPUTS]
    for u,limit in zip(clips,LEVELS):
        assert u.opt['view']=='sky' and u.opt['match']=='break01' and u.opt['split']==AT and u.opt['release']==OFF
        assert abs(u.opt['cap']*100-limit)<1.e-6
        assert u.opt['seconds']==6.34 and not u.opt['hold']
        u.check()
    return clips

def measure(clips):
    times=AT+np.arange(321)*.001
    def spread(key,at=times):
        v=np.array([np.interp(at,u.t,u.q[key])for u in clips])
        return number(np.ptp(v,axis=0).max())
    smry=dict(entry_speed_span_kmh=spread('kmh',[AT]),entry_x_span_m=spread('x',[AT]),entry_z_span_m=spread('z',[AT]),
        max_steering_span_deg=spread('steer_deg'),max_steering_command_span=spread('cmd_hand'),max_brake_span=spread('brake'),
        interval_launch_s=[AT,OFF],free_response_end_launch_s=6.04,
        note='Each run uses the same steering request and a different throttle cap until +0.32 s. Corrections after that point are independent. The final case repeats the original throttle ramp.',
        takes={})
    print('Across all six',smry,flush=True)
    assert smry['entry_speed_span_kmh']<.2 and smry['max_steering_span_deg']<1.5 and smry['max_brake_span']<.003
    curves=[];summary=[]
    for top,u in zip(LEVELS,clips):
        a=(u.t>=AT)&(u.t<=OFF)
        free=(u.t>=AT)&(u.t<=6.04)
        values=read(u,AT+.26)
        def first(z):
            ix=np.flatnonzero(free&z)
            return number(u.t[ix[0]]-AT)if ix.size else None
        j=np.flatnonzero(free)[np.argmax(-u.body[free])]
        h=values
        entry={k:number(v) for k,v in read(u,AT).items()}
        row=dict(name=u.name,throttle_cap_pct=top,max_matched_throttle_pct=number(u.q['gas'][a].max()*100),
            throttle_at_260ms_pct=number(h['pedal']),handwheel_at_260ms_deg=number(h['hand']),
            yaw_at_260ms_dps=number(h['yaw']),body_left_at_260ms_deg=number(h['out']),rear_alpha_at_260ms_deg=number(h['r']),
            rr_at_260ms_pct=number(h['rr']),rl_at_260ms_pct=number(h['rl']),max_matched_rr_pct=number(u.k[a,1].max()*100),
            max_matched_rear_abs_alpha_deg=number(np.abs(u.alpha[a,2:]).max()),peak_left_beta_to_650ms_deg=number(-u.body[j]),
            peak_left_beta_when_s=number(u.t[j]-AT),first_rr_above_25_s=first(u.k[:,1]>.25),
            first_alpha_above_fit_s=first((np.abs(u.alpha)>12.25).any(axis=1)),
            min_front_load_matched_N=number(u.fz[a,:2].min()),min_rear_load_matched_N=number(u.fz[a,2:].min()))
        print(u.name, *(row[key] for key in ['throttle_at_260ms_pct','yaw_at_260ms_dps','body_left_at_260ms_deg','rr_at_260ms_pct','max_matched_rr_pct','peak_left_beta_to_650ms_deg','first_rr_above_25_s']),flush=True)
        summary.append(row)
        smry['takes'][u.name]=dict(entry=entry,summary=row,clock=u.clocks(),settings=u.opt)
        t=AT+np.arange(-45,91)/100
        curves.append(dict(cap_pct=np.full(len(t),top),from_pickup_s=t-AT,**rows(u,t)))
    dump(REPORTS/'sweep.json',smry)
    with (REPORTS/'sweep-summary.csv').open('w',encoding='utf8',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(summary[0]))
        writer.writeheader();writer.writerows(summary)
    table('sweep-series.csv',{k:np.concatenate([q[k]for q in curves])for k in curves[0]})
    return smry

def plate(cases,pics,t,mode):
    out=Image.new('RGB',(W,H),BG)
    d=ImageDraw.Draw(out)
    text(d,35,31,'BENJAMIN  27     /     ASSETTO  CORSA     /     MICHIGAN  AUTOX',21,HOT,'bold')
    text(d,32,81,'Six throttle inputs on the same exit',43,INK,'bold')
    phase='APPROACH' if t<AT else 'MATCHED STEERING DEMAND' if t<=OFF else 'INDEPENDENT CORRECTIONS'
    text(d,1885,32,phase,21,MUTE,'semi','rm')
    text(d,1885,78,mode+'     /     %+.2f s'%(t-AT),33,INK,'num','rm')
    for i,(u,p,cap,color)in enumerate(zip(cases,pics,LEVELS,COLORS)):
        x=32+(i%3)*624
        y=124+(i//3)*427
        v=read(u,t)
        d.rectangle((x,y,x+607,y+413),fill=TILE)
        d.rectangle((x,y,x+607,y+3),fill=color)
        text(d,x+13,y+26,('Ramp to 56%' if cap==100 else '%d%% cap'%cap),25,color,'bold')
        text(d,x+595,y+26,'%.0f%% throttle     ·     '%v['pedal']+steer(v['hand'])+' steer',22,INK,'semi','rm')
        # Keep the full width and the centre of each camera frame.
        out.paste(p.crop((0,24,608,298)),(x,y+48))
        for j,(xx,label,value) in enumerate([(14,'Right rear slip',ppm(v['rr'])),(226,'Yaw rate','%+.0f°/s'%v['yaw']),(410,'Body sideslip',('%+.1f°'%v['out']).replace('-0.0','+0.0'))]):
            text(d,x+xx,y+347,label,22,MUTE,'semi')
            text(d,x+xx,y+385,value,33,WARN if not j and v['rr']>25 else INK,'num')
    if t<AT:caption='Each car enters at 38 km/h. The throttle caps apply for the first 0.32 s of pickup.'
    elif t<AT+.20:caption='Watch the inside rear tire. Higher throttle makes the car rotate faster.'
    elif t<=OFF:caption='At +0.26 s, four runs exceed 25% right rear slip, the upper bound of the R20 fit.'
    elif t<=5.91:caption='The steering commands now differ. The driver lifts and countersteers on the harder runs.'
    else:caption='The initial yaw difference develops into a larger slide. The strongest two cases reach about 25° of sideslip.'
    if mode=='REAL TIME' and t<AT-1.05:caption='Real-time replay with the bottom right car’s sound. Watch how quickly the rear steps out.'
    text(d,34,994,caption,27,INK,'semi')
    text(d,35,1041,'Positive yaw turns right. Positive sideslip is motion to the left. The inside front load drops below the R20 fit range in all six runs.',22,MUTE)
    return out

def poster(clips):
    for t,key in [(5.65,'pickup'),(5.983333333333333,'rotation')]:
        pics=[next(u.frames(t,1,608,342)).to_image()for u in clips]
        img=plate(clips,pics,t,'HELD FRAME')
        img.save(MEDIA/('Benjamin-'+key+'.jpg'),quality=96,subsampling=0)
        img.thumbnail((1152,648));img.save(TEMP/('six-'+key+'.png'))

def render(clips):
    # Slow motion with deliberate holds, followed by the same six runs in real time.
    start=269;end=377;real=128
    hold={333:57,339:139,351:91,359:140}
    n=4*(end-start)+sum(hold.values())+end-real
    audio=np.zeros((n*PER,2),dtype='f4')
    audio[-(end-real)*PER:]=fade(clips[-1].audio(real/60,end-real),.16)
    track=TEMP/'sweep.wav'
    audio_file(track,audio)
    dst=TEMP/'Benjamin-sweep.mp4'
    cmd=[FFMPEG,'-hide_banner','-nostdin','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
         '-s:v','1920x1080','-r','60','-i','pipe:0','-i',str(track),'-map','0:v','-map','1:a',
         '-vf','scale=iw:ih:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',*video_args(False,9),
         '-metadata','title=Benjamin | Six throttle inputs | Michigan AutoX',
         '-metadata','artist=Longhorn Racing Electric','-metadata','comment=Six AC practice tests. Silent quarter speed with holds, then normal speed with the high-throttle run audio.',str(dst)]
    cues=[]
    with (TEMP/'sweep-encode.log').open('wb')as log:
        work=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for at,mode in ((start,'¼ SPEED'),(real,'REAL TIME')):
                print(mode,len(cues)/60,flush=True)
                sources=[u.frames(at/60,end-at,608,342)for u in clips]
                for tick,group in enumerate(zip(*sources,strict=True),at):
                    pics=[p.to_image()for p in group];t=tick/60
                    def emit(caption,repeat,part):
                        dat=plate(clips,pics,t,caption).tobytes()
                        for _ in range(repeat):
                            work.stdin.write(dat)
                            cues.append((len(cues),len(cues)/60,t,t-AT,part))
                    if at==start and tick in hold:emit('HELD FRAME',hold[tick],2)
                    emit(mode,4 if at==start else 1,1 if at==start else 3)
        finally:
            work.stdin.close()
            status=work.wait(timeout=90)
            if status:raise RuntimeError((TEMP/'sweep-encode.log').read_text()[-820:])
    assert len(cues)==n
    info=place(dst,n,False)
    np.savetxt(REPORTS/'sweep-timeline.csv',np.asarray(cues),delimiter=',',fmt=['%d','%.6f','%.6f','%.6f','%d'],comments='',header='frame,video_s,launch_s,from_split_s,part')
    dump(REPORTS/'sweep-film.json',dict(video=info,holds=hold,parts=['unused','quarter speed','hold','real time'],
        audio='Real-time portion only. AC sound from highSky01.',sources=INPUTS))
    print(info,flush=True)
if __name__=='__main__':
    clips=captures()
    measure(clips);poster(clips)
    if '--encode' in sys.argv:render(clips)
