"""Power pickup comparison. Use separate, synchronized AC recordings and reference the captured tire channels."""
from footage import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from math import sqrt

W,H=1920,1080
INK='#fcfbf8';MUTE='#c3cbce';FADE='#8c999e';BG='#101519';TILE='#192126'
LIT='#7ce0ce';HOT='#ff854a';WARN='#ffbc6e';LINE='#343f44'
@lru_cache(None)
def font(s,weight='std'):
    root=Path(os.environ['WINDIR'])/'Fonts'
    fam={'std':'segoeui','bold':'segoeuib','num':'bahnschrift','semi':'seguisb'}[weight]
    return ImageFont.truetype(str(root/(fam+'.ttf')),s)
def text(d,x,y,t,size=26,color=INK,weight='std',anchor='lm'):
    d.text((int(x),int(y)),str(t),font=font(size,weight),fill=color,anchor=anchor)
def line(d,x,y,length,fraction,color):
    d.rounded_rectangle((x,y,x+length,y+8),radius=3,fill=LINE)
    if fraction>.001:d.rounded_rectangle((x,y,x+max(4,round(length*min(1,fraction))),y+8),radius=3,fill=color)
def read(u,t):
    g=lambda a:float(np.interp(t,u.t,a))
    return dict(kmh=g(u.q['kmh']),pedal=g(u.q['gas'])*100,brake=g(u.q['brake'])*100,
        hand=g(u.q['steer_deg']),yaw=g(u.yaw)*180/np.pi,out=-g(u.body),rl=100*g(u.k[:,0]),rr=100*g(u.k[:,1]),
        f=g(u.af),r=g(u.ar),ay=g(u.ay),motor=g(u.q['motor_Nm']))
def steer(v):
    return str(round(abs(v)))+'°'+(' R' if v>.5 else ' L' if v<-.5 else '')
def ppm(v):return ('%.1f%%'%v).replace('-0.0%', '0.0%')
def metric(d,x,y,title,value,color=INK):
    text(d,x,y,title,24,MUTE,'semi')
    text(d,x,y+46,value,42,color,'num')
def shot(u,t,pic):
    # The original camera picture fills the screen above a compact telemetry band.
    data=read(u,t)
    image=Image.new('RGB',(W,H),BG)
    image.paste(pic,(0,-92))
    d=ImageDraw.Draw(image)
    d.rectangle((0,0,W,91),fill=BG)
    text(d,37,42,'BENJAMIN  27',33,HOT,'bold')
    text(d,320,43,'Michigan AutoX  ’18    /    First right-hand exit',31,INK,'semi')
    text(d,W-37,43,'CHASE     ·     REAL TIME',24,MUTE,'bold','rm')
    d.rectangle((0,947,W,H),fill=BG)
    for x,key,val in [(40,'Speed','%.0f km/h'%data['kmh']),(337,'Throttle','%.0f%%'%data['pedal']),
        (649,'Steering',steer(data['hand'])),(974,'Yaw rate','%+.0f°/s'%data['yaw']),
        (1298,'Body sideslip','%+.1f°'%data['out']),(1616,'Right rear slip',ppm(data['rr']))]:
        metric(d,x,984,key,val,HOT if key=='Throttle' else INK)
    return image
def duo(calm,hard,t,L,R,mode='slow',hold=None):
    out=Image.new('RGB',(W,H),BG)
    d=ImageDraw.Draw(out)
    text(d,36,29,'BENJAMIN  27     /     MICHIGAN  AUTOX     /     ASSETTO  CORSA',22,HOT,'bold')
    text(d,34,79,'Power on corner exit',47,INK,'bold')
    phase='BEFORE PICKUP' if t<5.39 else 'MATCHED STEERING DEMAND' if t<=5.71 else 'INDEPENDENT CORRECTIONS'
    speed='REAL TIME' if mode=='real' else 'HELD FRAME' if hold else '¼ SPEED'
    text(d,1883,38,phase,22,MUTE,'semi','rm')
    text(d,1883,80,speed+'    /    %+.2f s'%(t-5.39),30,INK,'num','rm')
    for j,(case,pic,x,clr,name) in enumerate([(calm,L,32,LIT,'Gentler pickup'),(hard,R,970,HOT,'Hard pickup')]):
        v=read(case,t)
        d.rectangle((x,124,x+918,928),fill=TILE)
        d.rectangle((x,124,x+918,128),fill=clr)
        text(d,x+20,159,name,31,clr,'bold')
        text(d,x+898,159,'%.1f km/h     ·     '%v['kmh']+steer(v['hand'])+' steering',25,MUTE,'semi','rm')
        out.paste(pic,(x,191))
        y=743
        for dx,lb,value in [(20,'Throttle','%.0f%%'%v['pedal']),(223,'Yaw rate','%+.0f°/s'%v['yaw']),(450,'Body sideslip','%+.1f°'%v['out']),(688,'Right rear slip',ppm(v['rr']))]:
            metric(d,x+dx,y,lb,value,clr if dx==20 else WARN if dx==688 and v['rr']>25 else INK)
        line(d,x+21,833,873,v['pedal']*.01,clr)
        text(d,x+20,883,'Tire slip angles',24,MUTE,'std')
        text(d,x+242,883,'Front   %.1f°'%v['f'],26,INK,'num')
        text(d,x+448,883,'Rear   %.1f°'%v['r'],26,INK,'num')
        text(d,x+898,883,'%.2f g lateral'%abs(v['ay']),25,MUTE,'num','rm')
    if t<5.39:msg='Both runs enter at 38 km/h. Watch the right rear as the driver adds power.'
    elif t<5.56:msg='For 0.32 s, the steering demand matches. The left run caps throttle at 18%.'
    elif t<=5.71:msg='With the wheel unwinding, the hard pickup more than doubles the yaw rate.' if t>=5.65 else 'The right rear spins faster. The car starts to rotate into the turn.'
    else:msg='On the right, the rear keeps sliding after the lift. The driver countersteers.'
    if hold and abs(t-5.55)<.004:msg='The hard pickup brings right rear slip to 24%. Yaw rate is already 19°/s higher.'
    text(d,36,972,msg,32,INK,'semi')
    desc='Positive yaw turns right. Positive body sideslip means the car slides left relative to its nose.'
    if t>=5.56:desc='Right rear slip passes the R20 fit limit of 25% during this exit. The size of the slide is uncertain.'
    if t>6.12:msg='The hard pickup leads to a second swing as the rear regains grip.'
    text(d,36,1031,desc,25,WARN if t>=5.56 else MUTE)
    return out

def cases():return Clip('lowSky01'),Clip('highSky01'),Clip('break01')
def stills(calm,hard):
    for j,t in enumerate([5.4,5.55,5.65,5.7,5.983333333333333]):
        L,R=[next(c.frames(t,1,918,516)).to_image() for c in (calm,hard)]
        pic=duo(calm,hard,t,L,R,hold=True)
        if j in (2,4):
            pic.save(MEDIA/('Benjamin-comparison.jpg' if j==2 else 'Benjamin-after-lift.jpg'),quality=96,subsampling=0)
        pic.thumbnail((1024,576));pic.save(TEMP/('ab'+str(j)+'.png'))

def ab_metrics(calm,hard):
    times=np.arange(5.39,5.71001,.001)
    def compare(key,times=times):
        l,h=[np.interp(times,r.t,r.q[key]) for r in (calm,hard)]
        return float(np.max(np.abs(l-h)))
    first=(hard.t>5.39)&(hard.t<6.17)
    i=int(np.argmax(-hard.body*first))
    def table(t):
        return {label:{k:number(v) for k,v in read(take,t).items()}for label,take in [('gentle',calm),('hard',hard)]}
    report=dict(launch_reference_s=5.39,release_s=5.71,cap_percent=18,
        max_measured_steering_difference_deg=number(compare('steer_deg')),
        max_command_delta_normalized=number(compare('cmd_hand')),
        max_brake_delta=number(compare('brake')),speed_difference_at_split_kmh=number(compare('kmh',[5.39])),
        peak_outward_sideslip_deg=number(-hard.body[i]),peak_time_s=number(hard.t[i]),measurements={str(t):table(t) for t in [5.39,5.49,5.55,5.65,5.7,5.98]},
        slip_above_fit_s=number(hard.t[(hard.k[:,1]>.25)&first][0]),max_right_rear_slip_percent=number(hard.k[first,1].max()*100),
        max_tire_alpha_above_fit_s=number(hard.t[first&(abs(hard.alpha)>np.degrees(.2138028333693)).any(axis=1)][0]),
        sign='Yaw positive right. Positive outward sideslip for this right-hand exit is velocity to the left of the heading.',
        rig='Controller inputs from break01 between 5.39 s and 5.71 s after launch, capped at 18% in lowSky01. Independent driver after 5.71 s.')
    assert report['max_measured_steering_difference_deg']<1.0
    dump(REPORTS/'pickup.json',report)
    print('Key measurement',report['measurements']['5.65'],flush=True)
    return report

def fade(audio,seconds=.09,level=1):
    x=audio.copy()*level
    n=min(round(seconds*SOUND),len(audio)//2);amp=np.linspace(0,1,n)[:,None]
    x[:n]*=amp;x[-n:]*=amp[::-1]
    return x

def movie(calm,hard,chase):
    pre=-36
    stop=378
    enter=253
    end=377
    # Frames 333, 339 and 359 are held in the slow-motion analysis.
    holds={333:94,339:165,359:129}
    real=148
    n=(stop-pre)+(end-enter)*4+sum(holds.values())+(end-real)
    snd=np.zeros((n*PER,2),dtype='f4')
    snd[:(stop-pre)*PER]=fade(chase.audio(pre/60,stop-pre))
    snd[-(end-real)*PER:]=fade(hard.audio(real/60,end-real),.15)
    f=TEMP/'ab-mix.wav'
    audio_file(f,snd)
    dst=TEMP/'Benjamin-exit.mp4'
    cmd=[FFMPEG,'-hide_banner','-nostdin','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
         '-s:v','1920x1080','-r','60','-i','pipe:0','-i',str(f),'-map','0:v','-map','1:a',
         '-vf','scale=iw:ih:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',*video_args(False,13),
         '-metadata','title=Benjamin | Power on corner exit | Michigan AutoX',
         '-metadata','artist=Longhorn Racing Electric','-metadata','comment=AC footage. Chase, slow-motion comparison with analysis holds, then real time. Original game audio on real-time sections only.',str(dst)]
    timeline=[]
    with (TEMP/'exit-encode.log').open('wb') as log:
        job=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            def send(pic,t,count,cue):
                payload=pic.tobytes()
                for j in range(count):
                    job.stdin.write(payload)
                    timeline.append((len(timeline),len(timeline)/60,t,cue))
            for k,p in enumerate(chase.frames(pre/60,stop-pre,W,H),pre):
                send(shot(chase,k/60,p.to_image()),k/60,1,0)
            print('Real-time exit complete',flush=True)
            for a,mode in [(enter,'slow'),(real,'real')]:
                l=calm.frames(a/60,end-a,918,516);r=hard.frames(a/60,end-a,918,516)
                for k,(x,y) in enumerate(zip(l,r,strict=True),a):
                    X=x.to_image();Y=y.to_image()
                    t=k/60
                    if mode=='slow' and k in holds:
                        print('Freeze',k,len(timeline)/60,flush=True)
                        send(duo(calm,hard,t,X,Y,mode,True),t,holds[k],2)
                    send(duo(calm,hard,t,X,Y,mode),t,4 if mode=='slow' else 1,1 if mode=='slow' else 3)
        finally:
            job.stdin.close()
            result=job.wait(timeout=110)
            if result:raise RuntimeError((TEMP/'exit-encode.log').read_text()[-1300:])
    assert len(timeline)==n
    info=place(dst,n,False)
    np.savetxt(REPORTS/'exit-timeline.csv',np.asarray(timeline),delimiter=',',fmt=['%d','%.6f','%.6f','%d'],comments='',header='frame,video_s,launch_s,part')
    dump(REPORTS/'exit.json',dict(video=info,sources=[f.clocks()for f in [chase,calm,hard]],
         parts=['chase, 1x','side-by-side, 0.25x','held comparison','side-by-side, 1x'],holds=holds,
         audio='Real-time sections have their original game sound with gain and fades. Analysis section is silent.'))
    print(info,flush=True)

if __name__=='__main__':
    calm,hard,follow=cases()
    ab_metrics(calm,hard);stills(calm,hard)
    if '--encode' in sys.argv:movie(calm,hard,follow)
