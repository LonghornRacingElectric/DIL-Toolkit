"""Pilot, time, and film a single Michigan autocross pass in Assetto Corsa."""
from session_ax import *
from control import Driver
import argparse
def options():
    ap=argparse.ArgumentParser()
    ap.add_argument('name')
    ap.add_argument('--match',default='')
    ap.add_argument('--cap',type=float,default=1.)
    ap.add_argument('--split',type=float,default=5.39)
    ap.add_argument('--release',type=float,default=5.71)
    ap.add_argument('--hold',action='store_true')
    ap.add_argument('--drive',type=float,default=0.)
    ap.add_argument('--view',choices=['cockpit','follow','angles','low','sky','outside'],default='cockpit')
    for k,d in dict(lat=8.8,long=5.7,slow=7.4,top=105.,gap=1.27,blur=.78,lead=.088,look=1.,
                    advance=.085,peak=.84,kv=2.35,slew=3.8,tau=.031,fps=180.,sun=-32.,
                    seconds=150.,log=8.,until=1.e4).items():
        ap.add_argument('--'+k,type=float,default=d)
    for k in ['record','sound','show','stills']:
        ap.add_argument('--'+k,action='store_true')
    return ap.parse_args()
HEADER=('frame,sim_ms,stamp,x,y,z,hx,hz,kmh,rpm,gear,side_mps,forward_mps,yaw_rad_s,steer_deg,gas,brake,'
        'wheels_out,motor_Nm,practice,matching,paired,picture,cmd_hand,pit,vx,vz,steer_Nm,')
HEADER+=','.join(w+'_'+key for key in ('alpha','kappa','omega','Fz','grip','cx','cz','omega_native')for w in ['fl','fr','rl','rr'])
HEADER+=(',in_box,collision,cmd_gas,cmd_brake,t,qpc,progress_m,lateral_m,heading_rad,target_mps,path_curvature,'
         'aim_yaw,preview_k,accel_cmd,beta,aim_beta,hand_demand,stress,gas_req,brake_req,steer_req')
def drive(r,lab,car,opt):
    a,p=lab.a,lab.p
    ref=None
    if opt.match:
        assert opt.match.isalnum() and 0<=opt.cap<=1 and 0<=opt.split<opt.release
        ref=np.genfromtxt(TEMP/opt.match/'drive.csv',names=True,delimiter=',')
        assert ref['t'][-1]>=opt.release
    b.view(a,-1)
    if opt.view!='cockpit':
        prm={'follow':[0,-4.13,2.04,0,2.14,.14,43.6,.148],
             'low':[-1.68,-3.24,1.1,0,1.2,.18,44.0,.095],
             'sky':[0.,-5.,7.2,0,.4,.1,33.,.04],
             'outside':[0.,-5.,7.2,0,.4,.1,33.,.04],
             'angles':[2.95,3.85,1.,0,.1,.23,33,.05]}[opt.view]
        p[211:219]=prm;p[210]={'angles':2,'sky':3,'outside':4}.get(opt.view,1)
        b.view(a,prm[:7])
    assert sample(p)[19:22].tolist()==[0,1,0]
    stream=None
    if opt.record:
        from movie import Stream
        stream=Stream(r,p,s.read()['pid'],opt)
        stream.start()
    a[31:36]=0;a[30]=1;time.sleep(.32)
    assert a[37]==1
    a[34]=1;time.sleep(.45)
    assert a[42]==1
    if opt.stills:b.snap(a,r,1,'grid')
    if stream:time.sleep(.47)
    origin=sample(p)[1]
    p[220]=origin
    start=time.perf_counter();last=-1;rows=[];cross=None;reason='timeout';nextlog=0.
    try:
        while time.perf_counter()-start<opt.seconds+18:
            if p[600]==last:time.sleep(.0008);continue
            o=sample(p);qpc=time.perf_counter();last=o[0]
            t=(o[1]-origin)*.001
            if t>opt.seconds:break
            if stream and stream.error:raise RuntimeError(stream.error)
            meta=car.command(o,t)
            if ref is not None and opt.split<=t<opt.release:
                # Match the filmed driver's pedal and handwheel demands through the unwind.
                for k,col in enumerate(('gas_req','brake_req','steer_req')):
                    car.cmd[k]=float(np.interp(t,ref['t'],ref[col]))
                car.cmd[0]=min(car.cmd[0],opt.cap)
            if opt.hold and t>opt.release:
                car.cmd[0]=0;car.cmd[1]=0
                car.cmd[2]=car.cmd[2]*.92
            a[31:34]=car.cmd
            rows.append([*o,t,qpc,*meta,*car.cmd])
            loc,err,psi,des,k,ay,_,_,beta=meta[:9]
            if nextlog<=t:
                print('%.2fs  %5.1fm  %.1f/%.1f kmh  e %+.2f  steer %+.0f  gas %.2f  brake %.2f  beta %+.1f  k %.0f/%.0f'%(
                    t,loc,o[8],des*3.6,err,o[14],o[15],o[16],np.degrees(beta),o[34]*100,o[35]*100),flush=True)
                nextlog+=opt.log
            if loc>opt.until:reason='partial';break
            if cross is None and loc>=car.route.length:
                print('Finish',t,flush=True);cross=t
            if cross is not None and t>cross+.62:reason='complete';break
            if t>1 and (abs(err)>3.2 or abs(psi)>1.05 or abs(o[13])>3.65 or abs(beta)>.86):
                reason='excess deviation';break
    finally:
        a[31]=0;a[32]=.255;a[33]=0
        if stream:stream.finish()
        a[30]=0
        if len(rows):
            x=np.array(rows)
            assert len(HEADER.split(','))==x.shape[1],x.shape
            np.savetxt(r/'drive.csv',x,fmt='%.12g',delimiter=',',header=HEADER,comments='')
            print(reason, 't %.2f s progress %.1f max err %.2f speed %.1f kappa %.3f beta %.2f collision %.3f'%(x[-1,64],x[-1,66],abs(x[:,67]).max(),x[:,8].max(),x[:,34:36].max(),np.rad2deg(abs(x[:,74]).max()),x[:,61].max()),flush=True)
            dump(r/'run.json',dict(result=reason,cross=cross,markers=car.route.gates.tolist()))
def main():
    opt=options();car=Driver(opt)
    if opt.show:
        car.route.show()
        return
    r=plan(opt.name);dump(r/'options.json',vars(opt))
    with practice(r,opt.sound,opt.sun,opt.fps) as lab:drive(r,lab,car,opt)
if __name__=='__main__':main()
