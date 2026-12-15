"""Build a local viewer. Each recording keeps the matching AC telemetry."""
from timeline import *
import html
from PIL import Image

def rows(name):
    data=readcsv(REPORTS/(name+'.csv'))[::4]
    v=np.column_stack([data['kmh']*10,data['rpm'],data['steer_deg']*10,data['throttle']*100,
        data['brake']*100,data['progress_m']*10]).round().astype(int)
    return v.tolist()

def course(source):
    samples=readcsv(TEMP/source/'drive.csv')
    idx=np.flatnonzero(np.diff(samples['progress_m'])<-1500)+1
    assert len(idx)==2
    rows=samples[idx[0]:idx[1]]
    ds=np.arange(0,2455.5,2.)
    p=rows['progress_m']
    assert np.diff(p).min()>-.01
    x=np.interp(ds,p,rows['x'])
    z=np.interp(ds,p,rows['z'])
    m=281/np.ptp(z)
    vals=np.c_[11+(z-z.min())*m,9+(x.max()-x)*m]
    return np.round(vals,1).tolist()

def build():
    data={k:rows(k) for k in ('edit','cockpit','chase','exterior')}
    master=json.loads((REPORTS/'cockpit.json').read_text())
    marks=course(master['source'])
    def js(o):return json.dumps(o,ensure_ascii=True,separators=(',',':'))
    template=(HERE/'viewer.html').read_text(encoding='utf8')
    page=template.replace('@@READINGS@@',js(data)).replace('@@COURSE@@',js(marks))
    assert '@@' not in page
    for f in re.findall(r'(?:(?:src|href|poster)="|["\x27])(Benjamin-[a-zA-Z-]+\.(?:jpg|mp4))',page):
        assert (MEDIA/f).is_file(),f
    (MEDIA/'index.html').write_text(page,encoding='utf8',newline='\n')
    print('Verified local links and wrote viewer',len(page))
if __name__=='__main__':build()
