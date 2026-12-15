"""Single-file cockpit lap with a simultaneous chase inset and cockpit sound."""
from publish import *

def build():
    src=[MEDIA/('Benjamin-'+key+'.mp4') for key in ('cockpit','chase')]
    n=0
    for path in src:
        with av.open(str(path)) as c:
            v=c.streams.video[0]
            assert v.average_rate==RATE and (not n or v.frames==n)
            n=v.frames
    dest=TEMP/'Benjamin-both.mp4'
    # Keep the track, mirrors, front wheels, and instrument panel clear.
    vf=('[0:v]scale=1920:1080:flags=lanczos:in_range=tv:out_range=tv[main];'
        '[1:v]scale=576:324:flags=lanczos:in_range=tv:out_range=tv,'
        'pad=iw+4:ih+4:2:2:color=0x131618[rear];'
        '[main][rear]overlay=W-w-24:24:shortest=1[out]')
    opts=encode_options(False)
    del opts[opts.index('-cq'):opts.index('-cq')+2]
    del opts[opts.index('-c:a'):opts.index('-movflags')]
    opts[opts.index('-b:v')+1]='13M'
    opts[opts.index('-maxrate:v')+1]='18M'
    ffmpeg(['-y','-threads','5','-i',src[0],'-threads','5','-i',src[1],
        '-filter_complex_threads','6','-filter_complex',vf,'-map','[out]','-map','0:a:0',
        *opts,'-c:a','copy','-metadata','title=Benjamin 2027 | Magione | Both cameras',
        '-metadata','artist=Longhorn Racing Electric','-metadata',
        'comment=AC solo practice. Separate runs with scripted driving synchronized at launch. Cockpit audio.',dest])
    stats=validate_video(dest,n,False)
    shutil.copyfile(dest,MEDIA/dest.name)
    assert sha(MEDIA/dest.name)==stats['sha256']
    save(REPORTS/'both.json',dict(base=src[0].name,inset=src[1].name,audio=src[0].name,output=stats))
    print(stats)
if __name__=='__main__':build()
