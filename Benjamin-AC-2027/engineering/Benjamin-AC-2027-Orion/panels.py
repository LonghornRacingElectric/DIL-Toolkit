"""Thin sandwich panels use the true CAD planform with one face on each side.
Collapsing the skins and internal cores together leaves small triangles fighting for depth."""
from geometry import *
import shapely as shp

PANELS={2010,2081,2087,1880,1917,2061,2062,2082,2091}
SKIP=PANELS|{1879,1897,1907,1918,1932,1938}

def outlines(parts):
    result={}
    for i in sorted(PANELS):
        p=next(z for z in parts if z.src=='main' and z.i==i and z.k==0)
        v,t,n=p.geo()
        for si in ([1,-1] if i==2010 else [int(np.sign(v[:,1].mean()))]):
            xyz=v[t]
            xyz=xyz[xyz[:,:,1].mean(1)*si>0]
            y=xyz[:,:,1]*si
            a,b=float(y.min()),float(y.max())
            if i==2081:a,b=.6730,.6778
            if i==2087:a,b=.6730,.6778
            if i in (1880,1917):a,b=.6795,.68605
            u=xyz[:,:,[0,2]]
            z=np.abs(np.linalg.det(u[:,1:]-u[:,:1]))
            u=u[z>1e-10]
            # Quantize projection, then discard individual bolt holes and embedded cores.
            polygons=shp.polygons(u)
            shape=shp.union_all(polygons,grid_size=.00005)
            pieces=[poly for poly in shp.get_parts(shape) if poly.area>.001]
            piece=max(pieces,key=lambda g:g.area)
            full=shp.Polygon(piece.exterior)
            assert full.area>.009,(i,full.area)
            result[str(i)+'_'+str(si)]=[a,b,list(full.exterior.coords)]
    (TMP/'outlines.json').write_text(json.dumps(result))
    return result


def panels(b,parts):
    path=TMP/'outlines.json'
    outlines_data=json.loads(path.read_text()) if path.exists() else outlines(parts)
    for key,(yi,yo,c) in outlines_data.items():
        i,si=map(int,key.split('_'))
        poly=shp.Polygon(c).simplify([.00048,.0016,.0038][b.lod])
        assert poly.is_valid and poly.area>.009
        poly=shp.orient_polygons(poly)
        tris=np.array([np.array(t.exterior.coords)[:3] for t in shp.get_parts(shp.constrained_delaunay_triangles(poly))])
        verts,idx=np.unique(tris.reshape(-1,2),axis=0,return_inverse=True)
        idx=idx.reshape(-1,3)
        x=verts[:,0];z=verts[:,1]
        for outer in [False,True]:
            yy=si*(yo if outer else yi)
            nn=(1 if outer else -1)*si
            p=np.c_[np.full(len(x),yy),z,x+XF]
            n=np.broadcast_to([nn,0,0],p.shape)
            tri=idx.copy()
            q=p[tri]
            inv=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])[:,0]*nn<0
            tri[inv]=tri[inv,::-1]
            if i==2010 and outer:
                uv=np.c_[.5-si*(x+1.573)/.694,(1.088-z)/.664]
                b.add('CHASSIS',None,p,tri,n,uv,'plate')
            elif i in (2081,2087) and outer:
                uv=np.c_[.5-si*(x-.625)/.559,(.257-z)/.205]
                b.add('CHASSIS',None,p,tri,n,uv,'frontPlate')
            elif i in (1880,1917) and outer:
                uv=np.c_[.5-si*(x+1.038)/.468,(.435-z)/.377]
                b.add('CHASSIS',None,p,tri,n,uv,'podPlate')
            else:
                b.add('CHASSIS',None,p,tri,n,np.c_[x,z]*5,'carbon')
        if b.lod<2:
            rim=b.proc('CHASSIS','graphite')
            points=np.array(poly.exterior.coords)
            for a,d in zip(points,points[1:]):
                def pt(q,y):return [y*si,q[1],q[0]+XF]
                outward=unit(np.array([0.,a[0]-d[0],d[1]-a[1]]))
                rim.quad(pt(a,yi),pt(a,yo),pt(d,yo),pt(d,yi),outward)

if __name__=='__main__':
    data=outlines(load_all(False))
    for k,(_,_,p) in data.items():
        q=shp.Polygon(p).simplify(.00048)
        print(k,round(q.area,5),len(q.exterior.coords),np.round(q.bounds,3))
