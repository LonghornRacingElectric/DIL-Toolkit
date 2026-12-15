"""Three real-time excerpts, with the same cockpit telemetry and sound throughout."""
from render import *
# The times below are elapsed video times on the clean camera MP4 files.
CUTS=[
 (0.,3.65,'exterior'),(3.65,8.65,'cockpit'),(8.65,12.90,'chase'),
 (39.10,40.85,'cockpit'),(40.85,43.65,'exterior'),(43.65,45.53,'chase'),(45.53,47.90,'exterior'),
 (61.80,64.27,'chase'),(64.27,67.52,'exterior'),(67.52,71.99,'exterior'),
 (71.99,75.99,'cockpit'),(75.99,4766/60,'exterior')]
def hud_frame(j,first):
    # Refresh at 30 Hz and on each cut. Preserve the single-frame right rear peak.
    return j if j==first or j==2517 else j-j%2

def scene(t):
    if t<4.10:return 'Grid launch','Benjamin 27  ·  R20  ·  No aero'
    if t<8.65:return 'First right','Power comes in as the wheel unwinds'
    if t<39:return 'Tight left','Front slip angle reaches 9.4°'
    if t<41.18:return 'Left to right','Watch the lighter rear tire'
    if t<44:return 'Inside rear spins','Right rear peaks at 39.9% slip'
    if t<60:return 'Back on power','The loaded tire changes sides'
    if t<64.53:return 'Picking up speed','Watch the throttle through the esses'
    if t<67.52:return 'Fast exit','2.8° of sideslip at 87 km/h'
    if t<72.2:return 'Peak cornering','1.31 g lateral in the transition'
    if t<75.93:return 'Final slalom','Watch the wheel and rear tires'
    return 'Across the line','1:14.855 between the timing gates'

def pace(t):
    mins=int(t//60)
    return '%d:%05.2f'%(mins,t%60)

def video_frame(q,j,im=None):
    # One panel for the driver state, one for the short history of both rear tires.
    page=Image.new('RGB',(1920,1080),BG)
    if im is not None:page.paste(im,(0,0))
    d=ImageDraw.Draw(page)
    t=j/60
    r=q[j]
    x=1625;end=1895
    text(d,x,32,'BENJAMIN   /   27',24,HOT,'bold')
    text(d,x-2,100,'%d'%round(r['kmh']),84,INK,'num')
    text(d,end,115,'km/h',28,MUTE,'semi','rm')
    d.line((x,154,end,154),fill=FADE1,width=1)
    for key,y,label,clr in [('throttle_pct',193,'Throttle',LIT),('brake_pct',265,'Brake',HOT)]:
        text(d,x,y,label,23,MUTE,'semi')
        text(d,end,y,'%d%%'%round(r[key]),29,INK,'num','rm')
        line(d,x,y+23,270,max(0.,r[key]/100),clr)
    # Body-referenced horizontal acceleration. The two circles mark 0.5 g and 1.0 g.
    cx=1760;cy=453;scale=86
    text(d,x,344,'Acceleration',22,MUTE,'semi')
    text(d,end,344,'1 g ring',20,MUTE,'semi','rm')
    for rad in [scale,scale//2]:d.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),outline='#506066',width=2)
    for i in [-1,1]:
        d.line((cx,cy,cx+int(1.36*i*scale),cy),fill='#364346',width=2)
        d.line((cx,cy,cx,cy+int(1.08*i*scale)),fill='#364346',width=2)
    def p(i):return (int(cx+scale*q['lateral_g'][i]),int(cy-scale*q['longitudinal_g'][i]))
    pts=[p(i)for i in range(max(0,j-42),j+1)]
    if len(pts)>=2:
        for n,(a,b)in enumerate(zip(pts,pts[1:])):
            f=(n+1)/len(pts)
            d.line([a,b],fill=(int(44+80*f),int(70+146*f),int(71+131*f)),width=5)
    xx,yy=pts[-1];d.ellipse((xx-7,yy-7,xx+7,yy+7),fill=INK)
    text(d,x,582,'Lateral',23,MUTE,'semi');text(d,end,582,'%.2f g'%abs(r['lateral_g']),32,INK,'num','rm')
    d.line((x,610,end,610),fill=FADE1,width=1)
    signed=lambda v,fmt,unit:(fmt%abs(v))+unit+(' R'if v>.05 else ' L' if v<-.05 else '')
    hand=steer(r['steering_deg'])
    for y,lab,num in [
       (646,'Steering',hand),(694,'Yaw rate',signed(r['yaw_dps'],'%.0f','°/s')),
       (742,'Sideslip',signed(-r['beta_left_deg'],'%.1f','°')),
       (814,'Front slip angle','%.1f°'%r['front_slip_deg']),(862,'Rear slip angle','%.1f°'%r['rear_slip_deg'])]:
        text(d,x,y,lab,23,MUTE,'semi');text(d,end,y,num,30,INK,'num','rm')
    d.line((x,779,end,779),fill=FADE1,width=1)
    d.line((0,900,1920,900),fill=FADE1,width=2)
    title,note=scene(t)
    text(d,30,936,'MICHIGAN  AUTOX   /   '+pace(t),22,HOT,'bold')
    text(d,29,989,title,43,INK,'bold')
    text(d,30,1043,note,24,MUTE,'semi')
    d.line((508,927,508,1054),fill=FADE1,width=2)
    text(d,535,938,'Rear tire slip',25,INK,'semi')
    text(d,775,938,'Last 3 seconds',21,MUTE,'semi')
    text(d,1518,938,'R20 fit ends at 25%',22,WARN,'semi','rm')
    left=540;right=1516
    def h(k):return int(1050-2.1*k)
    d.line((left,h(0),right,h(0)),fill='#506066',width=2)
    for idx in range(left,right,14):d.line((idx,h(25),idx+7,h(25)),fill='#b88b54',width=2)
    for v in [1,2,3]:
        xx=round(right-(right-left)*v/3)
        d.line((xx,h(41),xx,h(-2)),fill='#364346',width=2)
    for idx,(k,tag,clr)in enumerate([('rl_pct','Left rear',LIT),('rr_pct','Right rear',HOT)]):
        pts=[(round(right-(j-i)*(right-left)/180),h(q[k][i]))for i in range(max(0,j-180),j+1)]
        if len(pts)>1:d.line(pts,fill=clr,width=4,joint='curve')
        xx,yy=pts[-1]
        d.ellipse((xx-6,yy-6,xx+6,yy+6),fill=clr)
        y=956+68*idx
        text(d,1570,y,tag,25,clr,'semi')
        text(d,end,y,('%.1f%%'%r[k]).replace('-0.0%','0.0%'),39,clr,'num','rm')
    return page
FADE1='#344247'

def preview(sources,q):
    for j,(v,t)in enumerate([('exterior',41.95),('cockpit',5.9),('exterior',65.9),('exterior',69.73333)]):
        img=next(sources[v].frames(round(t*60)/60-.8,1,1600,900)).to_image()
        result=video_frame(q,round(t*60),img)
        if not j:result.save(MEDIA/'Benjamin-limit.jpg',quality=96,subsampling=0)
        result.thumbnail((1000,563));result.save(TEMP/('limit%d.png'%j))

def encode(sources,q):
    blocks=[]
    for a,b,c in CUTS:
        start=round(a*60);stop=round(b*60)
        blocks.append((start,stop,c))
        assert stop>start
    n=sum(b-a for a,b,c in blocks)
    sound=sources['cockpit'].audio(-.8,4766)
    timeline=[(i,c)for a,b,c in blocks for i in range(a,b)]
    audio=np.vstack([sound[a*PER:b*PER]for a,b,c in blocks])
    # Only fade across a genuine jump in time. All camera changes keep the cockpit sound.
    for j in range(1,len(timeline)):
        if timeline[j][0]!=timeline[j-1][0]+1:
            f=j*PER;m=round(.063*SOUND);ramp=np.linspace(0,1,m)[:,None]
            audio[f-m:f]*=1-ramp;audio[f:f+m]*=ramp
    track=TEMP/'at-limit.wav';audio_file(track,audio)
    dst=TEMP/'Benjamin-limit.mp4'
    cmd=[FFMPEG,'-hide_banner','-nostdin','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
        '-s:v','1920x1080','-r','60','-i','pipe:0','-i',str(track),'-map','0:v','-map','1:a',
        '-vf','scale=iw:ih:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',*video_args(False,14),
        '-metadata','title=Benjamin | At the limit | FSAE Michigan AutoX',
        '-metadata','artist=Longhorn Racing Electric','-metadata','comment=AC practice. Three excerpts in real time. Cockpit sound and data across the synchronized recordings.',str(dst)]
    with (TEMP/'limit-encode.log').open('wb')as log:
        h=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            count=0
            for a,b,c in blocks:
                print(a,b,c,flush=True)
                for j,fr in enumerate(sources[c].frames(a/60-.8,b-a,1600,900),a):
                    if hud_frame(j,a)==j:pic=video_frame(q,j)
                    pic.paste(fr.to_image(),(0,0))
                    h.stdin.write(pic.tobytes());count+=1
            assert count==n
        finally:
            h.stdin.close()
            status=h.wait(timeout=100)
            if status:raise RuntimeError((TEMP/'limit-encode.log').read_text()[-760:])
    info=place(dst,n,False)
    dump(REPORTS/'limit.json',dict(video=info,
        audio='Cockpit audio throughout with 63 ms fades at time jumps.',data='Cockpit values at 30 Hz. Camera runs aligned by launch.',
        timebase='60 Hz full-length movie frames, stop excluded',
        cuts=[dict(start_frame=a,stop_frame=b,view=c)for a,b,c in blocks]))
    with (REPORTS/'limit-timeline.csv').open('w',encoding='utf8',newline='')as out:
        w=csv.writer(out);w.writerow(['frame','video_s','lap_movie_frame','lap_movie_s','view'])
        for j,(i,c)in enumerate(timeline):w.writerow([j,'%.6f'%(j/60),i,'%.6f'%(i/60),c])
    print(info,flush=True)
if __name__=='__main__':
    sources=cameras(['cab07','tail07b','beauty07'])
    q=readcsv(REPORTS/'cockpit.csv')
    preview(sources,q)
    if '--encode'in sys.argv:encode(sources,q)
