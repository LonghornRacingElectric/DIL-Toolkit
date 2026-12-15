"""Low-cost moving pieces and detail surfaces on top of the native rig."""
from geometry import *
from common import sha
from tyre_shader import bind

def tires(b):
    # Exterior radial contour sampled from the Orion mounted tire in CAD millimetres.
    # Width, rolling envelope and bead seats then fit the R20 in the existing DIL.
    steps=(56,32,20)[b.lod]
    rad=[(60.3,203.2),(71,201.8),(81,197.7),(89.5,191.1),(96.1,182.6),(100.2,172.6),
         (101.6,161.9),(100.2,151.2),(96.1,141.3),(89.5,132.7),(81,126.2),(71,122.1)]
    if b.lod==0:rad=[rad[i] for i in (0,1,2,3,4,6,8,10,11)]
    if b.lod==1:rad=rad[::2]+[rad[-1]]
    if b.lod==2:rad=[rad[i] for i in (0,3,6,9,11)]
    width=V['tire']['WIDTH']
    profile=[(x/101.6*width/2,r/203.2*R) for x,r in rad]
    profile=[(-x,y) for x,y in reversed(profile)]+profile
    for c in WHEELS.values():
        node='WHEEL_'+c
        si=1 if c[0]=='L' else -1
        # Shared normals across the transverse profile. Do not draw the hidden carcass.
        v=np.array([[si*x,y*math.cos(a),y*math.sin(a)]
                    for x,y in profile for a in np.arange(steps)*math.tau/steps])
        dx,dr=np.gradient(np.array(profile),axis=0).T
        n=unit(np.array([[-si*dr[i],dx[i]*math.cos(a),dx[i]*math.sin(a)]
                         for i in range(len(profile)) for a in np.arange(steps)*math.tau/steps]))
        i=np.arange(steps*(len(profile)-1))
        j=i//steps*steps+(i+1)%steps
        t=np.vstack([np.c_[i,j,j+steps],np.c_[i,j+steps,i+steps]])
        g=v[t]
        inv=(np.cross(g[:,1]-g[:,0],g[:,2]-g[:,0])*n[t].mean(1)).sum(1)<0
        t[inv]=t[inv,::-1]
        # Isolate shoulder and tread so that only the sidewall can sample text.
        for face in (-1,0,1):
            start=len(rad)-1
            row=t.min(1)//steps
            mask=(row<start) if face==-1 else (row>start) if face==1 else (row==start)
            v2,t2,n2=subset(v,t,n,mask)
            uv=np.c_[.5-v2[:,2]*si*face/(R*2.05),.5-v2[:,1]/(R*2.05)]
            if not face:uv[:]=.5
            b.add(node,None,v2,t2,n2,uv,'sidewall')


def electronics(b):
    if b.lod<2:
        for level in ('HR','LR'):
            base=b.nodes['COCKPIT_'+level]
            angle=math.radians(10)
            pp=np.array([0,.577,XF-.1652])
            u=np.array([1,0,0])
            v=np.array([0,math.cos(angle),math.sin(angle)])
            n=np.array([0,math.sin(angle),-math.cos(angle)])
            # Mount on the outer face of the cover, a few mm above the display glass.
            def rect(w,h,gap):
                return [pp+u*w*dx+v*h*dy+n*gap for dx,dy in [(1,-1),(-1,-1),(-1,1),(1,1)]]
            b.proc(base,'black').quad(*rect(.064,.036,.009),n)
            base.mesh('dash','BENJAMIN_DISPLAY_'+level,shadow=False).quad(*rect(.056,.030,.0105),n)
            # Thin yellow retaining bezel and red cap on the dash's right side.
            if level=='HR':
                for c,s in [(np.array([-.082,.59,XF-.19]),1)]:
                    b.proc(base,'egold').tube(c,c+n*.005,.0225,22)
                    b.proc(base,'red').tube(c+n*.005,c+n*.018,.016,18,.018)
                b.proc(base,'amber').tube([.063,.593,XF-.188],[.063,.593,XF-.201],.006,12)
    bb=b.body
    # Lens and boards replace 154 separate light/PCB primitives.
    b.proc(bb,'black').box((0,.431,XF-1.498),(.045,.069,.012))
    lamp=bb.mesh('light','CHASSIS_light',shadow=False)
    lamp.box((0,.431,XF-1.505),(.038,.061,.004))
    b.proc(bb,'black').box((0,1.048,XF-1.008),(.101,.034,.05))
    b.proc(bb,'amber').box((0,1.054,XF-.981),(.095,.024,.012))
    b.proc(bb,'amber').box((0,1.054,XF-1.036),(.095,.024,.011))


def mirrors(b):
    if b.lod>1:return
    for si,label in [(1,'L'),(-1,'R')]:
        tip=np.array([.363*si,.582,XF-.202])
        b.proc('CHASSIS','graphite').tube([.255*si,.508,XF-.230],tip,.007,10 if b.lod==0 else 6,r2=.009)
        b.proc('CHASSIS','tubing').ellipsoid(tip,(.069,.036,.029),16 if b.lod==0 else 8)
        face=b.body.mesh('mirror','B27_MIRROR_'+label,shadow=False)
        t=np.arange(24)*math.tau/24
        x,y=np.cos(t),np.sin(t)
        xyz=tip+np.c_[.063*x,.031*y,.005*si*x-.03]
        face.add(xyz,[(0,k,k+1) for k in range(1,23)],unit(np.array([si*.08,0,-1.])),
                 np.c_[(.21 if si>0 else .79)-.185*x,.5-.34*y])


def cooling(b):
    # Exterior envelopes of the finned parts. No internal threads or radiator fins.
    b.proc('CHASSIS','titanium').box([.02,.391,XF-1.109],(.330,.097,.188))
    b.proc('CHASSIS','black').box([.027,.520,XF-1.247],(.394,.119,.032))
    if b.lod==2:return
    m=b.proc('CHASSIS','aluminum','alloy')
    for y in (.466,.575):m.box((.027,y,XF-1.267),(.396,.008,.009))
    for i in range(3):
        c=[.027+(i-1)*.124,.52,XF-1.267]
        b.proc('CHASSIS','tubing').tube(c,[*c[:2],c[2]-.018],.052,18)
        b.proc('CHASSIS','graphite').tube([*c[:2],c[2]-.018],[*c[:2],c[2]-.021],.016,12)
        if b.lod==0:
            for theta in np.arange(5)*math.tau/5:
                a=np.array([math.cos(theta),math.sin(theta),0]);p=np.array([-a[1],a[0],0])
                q=np.array(c)-[0,0,.019]
                b.proc('CHASSIS','black').quad(q+a*.014-p*.005,q+a*.014+p*.005,q+a*.048+p*.020,q+a*.048,[0,0,-1])
    for si in (1,-1):
        # A thin strip of trim on the inside rails is visible while seated.
        b.proc('CHASSIS','orange').tube((si*.232,.517,XF-.171),(si*.313,.430,XF-.71),.0055,8)


def pilot(b):
    # Neutral arm pose uses the same two-link construction as the display script.
    root=b.nodes['B27_PILOT']
    steps=(10,8,6)[b.lod]
    upper=.305;lower=.306
    for si,name in [(1,'L'),(-1,'R')]:
        shoulder=np.array([si*.178,.551,XF-.867])
        hand=np.array([si*.104,.509-.467*.010,XF-.328-.884*.010])
        axis=unit(hand-shoulder);length=np.linalg.norm(hand-shoulder)
        pole=np.array([si*.37,-1.,-.20])
        reach=(length**2+upper**2-lower**2)/(2*length)
        elbow=shoulder+axis*reach+unit(pole-axis*np.dot(pole,axis))*math.sqrt(max(.0001,upper**2-reach**2))
        if b.lod<2:
            for a,c in [(shoulder+[-si*.055,.055,-.041],[.088*si,.598,XF-.766]),
                        ([.088*si,.598,XF-.766],[.043*si,.325,XF-.541])]:
                b.proc(root,'belt','fabric').tube(a,c,.0235,steps)
            b.proc(root,'silver','alloy').box([.094*si,.574,XF-.746],[.05,.017,.035])
            b.proc(root,'belt','fabric').tube([si*.117,.565,XF-.808],[si*.115,.583,XF-.882],.021,steps)
        def arm(name,a,bb):
            node=root.child(name,a)
            b.nodes[name]=node
            z=unit(bb-a);x=unit(np.cross([0,1,0],z))
            node.mat[:3,:3]=np.array([x,np.cross(z,x),z])
            return node
        upper_arm=arm('B27_BICEPS_'+name,shoulder,elbow)
        forearm=arm('B27_WRIST_'+name,elbow,hand)
        b.proc(upper_arm,'suit').tube([0,0,0],[0,0,upper],.064,steps,.047)
        b.proc(upper_arm,'suit').ellipsoid([0,0,.012],[.063,.064,.067],steps)
        b.proc(forearm,'sleeve').tube([0,0,0],[0,0,lower-.024],.048,steps,.036)
        b.proc(forearm,'suit').ellipsoid([0,0,0],[.048,.048,.048],steps)
        b.proc(forearm,'rubber').ellipsoid([0,0,lower],[.037,.042,.046],steps)
        if not b.lod:
            for node,z,col,r in [(upper_arm,.086,'ivory',.060),(forearm,.22,'ivory',.041),(forearm,.24,'black',.041)]:
                b.proc(node,col).tube([0,0,z],[0,0,z+.013],r,steps,r-.001)
            b.proc(forearm,'suit').ellipsoid([0,0,lower-.021],[.039,.041,.038],steps)
            b.proc(forearm,'ivory').ellipsoid([-si*.025,.021,lower-.006],[.014,.013,.033],8)
    # Helmet top/brow and pivot detailing on the supplied driver envelope.
    if not b.lod:
        for si in (1,-1):
            b.proc(root,'black').tube([si*.136,.794,XF-.883],[si*.144,.794,XF-.883],.020,14)
            b.proc(root,'silver').tube([si*.144,.794,XF-.883],[si*.146,.794,XF-.883],.008,10)


def build(folder):
    parts=load_all(False)
    results={}
    for j in range(3):
        b=Batch(j);b.read_cad(parts)
        tires(b);electronics(b);mirrors(b);cooling(b);pilot(b)
        counts=b.finish()
        name=ID+['','_lod_b','_lod_c'][j]+'.kn5'
        f=folder/name;b.sc.save(f)
        bind(f,j)
        results[name]=dict(bytes=f.stat().st_size,sha256=sha(f),triangles=sum(x[3] for x in counts),
                           vertices=sum(x[2] for x in counts),meshes=len(counts),materials=len(b.sc.materials),
                           parts=counts)
    return results

if __name__=='__main__':
    res=build(TMP/'geometry')
    (TMP/'geometry.json').write_text(json.dumps(res,indent=2))
