"""Drive and record a single continuous session from the actual installed Benjamin."""
from session_drive import *
from line import Course, driver
import csv,argparse
def drive(r,lab,opt):
    a,p=lab.a,lab.p
    assert p[100]==677 and p[103]==0 and p[104]==0
    n=int(p[102])
    signal=p[300000:300000+5*n].reshape(-1,5).copy()
    route=Course(signal,opt.lat,opt.long,opt.slow,opt.top,opt.blend)
    b.view(a,-1)
    if opt.view!='cockpit':
        view=dict(chase=[0,-4.42,1.82,0,2.82,.16,39.5,.121],
                  front=[2.35,3.99,1.08,0,.07,.26,30.5,.062],
                  rear=[-2.58,-3.51,1.02,0,.12,.28,32.5,.071],
                  side=[4.35,.46,.62,0,.31,.26,30.5,.047],
                  high=[0,-6.55,3.65,0,2.38,.0,39.5,.22])
        view['follow']=[0,-4.53,2.39,0,3.11,.18,39.2,.202]
        view['tight']=[-1.1,-3.13,1.07,.1,1.17,.23,45.5,.126]
        params=view.get(opt.view,view['chase'])
        p[211:219]=params
        p[210]=2 if opt.view=='angles' else 1
        b.view(a,params[:7])
    stream=None
    if opt.record:
        from movie import Stream
        stream=Stream(r,p,s.read()['pid'],opt)
        stream.start()
    a[31:36]=0;a[30]=1;time.sleep(.27)
    assert a[37]==1
    a[34]=1;time.sleep(.42)
    assert a[42]==1
    if opt.stills: b.snap(a,r,1,'grid')
    if stream:time.sleep(.43)
    start=time.perf_counter()
    start_sim=a[5]
    p[220]=start_sim
    samples=[]
    last=0;last_frame=-1;warn='';num=0;crossing=None;past=False
    cmd=np.zeros(3)
    try:
        while True:
            t=time.perf_counter()-start
            if t>opt.seconds+12:
                warn='time limit';break
            if a[1]==last_frame:
                time.sleep(.001);continue
            last_frame=a[1]
            now=float(a[5]-start_sim)*.001
            if now>=opt.seconds:break
            if stream and stream.error:raise RuntimeError(stream.error)
            dt=float(np.clip(now-last,.00025,.04));last=now
            speed=a[40]/3.6
            status=driver(route,p,speed,cmd,dt,now)
            a[31:34]=cmd
            progress,err,psi,vdes,curv,yaw,desired_curv=status
            samples.append([now,t,time.perf_counter(),*status,a[40],a[41],a[43],a[44],a[45],a[49],p[105],p[106],p[107],p[108],p[110],p[115],p[117],p[118],a[1],p[119],p[125]])
            if num<=now:
                print('%.1fs  %3.0fm  %.1f/%.1f kmh  error %+.2f m  heading %+.2f deg  steering %.1f deg  gas %.2f brake %.2f off %d'%(
                    now,progress,speed*3.6,3.6*vdes,err,np.degrees(psi),a[45],a[43],a[44],p[115]),flush=True)
                num+=opt.log
            if now>5 and (abs(err)>4.6 or abs(psi)>1.0 or abs(yaw)>2.5 or p[115]>2):
                warn='left target corridor';break
            if now>60 and 2150<progress<2270:past=True
            if progress<20 and opt.lap and past and crossing is None:
                print('Lap completed',now,flush=True);crossing=now
            if crossing is not None and now>crossing+2.12:break
            time.sleep(.001)
    finally:
        a[31]=0;a[32]=.23;a[33]=0
        if stream:stream.finish()
        a[30]=0
        arr=np.asarray(samples)
        if len(arr):
            np.savetxt(r/'drive.csv',arr,fmt='%.12g',delimiter=',',comments='',
              header='t,wall,qpc,progress_m,lateral_m,heading_rad,target_mps,command_curvature,yaw_rad_s,path_curvature,kmh,rpm,gas,brake,steer_deg,motor_Nm,x,y,z,hx,hz,wheels_out,side_mps,forward_mps,frame,stamp,picture')
            print('Run',len(arr),'frames. abs path error, max speed, max wheel count out, max sideslip',np.round([abs(arr[100:,4]).max(),arr[:,10].max(),arr[:,21].max(),np.degrees(np.abs(np.arctan2(arr[arr[:,10]>20,22],arr[arr[:,10]>20,23])).max())],3),warn,flush=True)
    if warn: print('Check',warn,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('name')
    for flag,default in (('seconds',38.),('top',129.),('lat',8.6),('long',5.9),('slow',7.0),('blend',.24),('fps',140.),('log',3.),('sun',24.),('delay',0.)):
        ap.add_argument('--'+flag,type=float,default=default)
    for flag in ('record','sound','stills','lap'):
        ap.add_argument('--'+flag,action='store_true')
    ap.add_argument('--view',default='cockpit')
    opt=ap.parse_args()
    r=plan(opt.name)
    dump(r/'options.json',vars(opt))
    with practice(r,sound=opt.sound,sun=opt.sun,fps=opt.fps) as lab:
        drive(r,lab,opt)
