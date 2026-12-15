"""Make lighter 720p30 copies of the full run and the short power test."""
from footage import *

def make(key,name,k):
    src=MEDIA/('Benjamin-'+key+'.mp4')
    dest=MEDIA/('Benjamin-'+name+'-preview.mp4')
    passes=TEMP/('preview-'+key+'-rate')
    args=['-y','-threads','6','-i',src,'-map','0:v:0',
        '-vf','fps=30,scale=1280:720:flags=lanczos:in_range=tv:out_range=tv',
        '-c:v','libx264','-threads','10','-profile:v','high','-level:v','4.0',
        '-g','60','-pix_fmt','yuv420p','-preset','medium','-b:v',str(k)+'k',
        '-maxrate',str(round(k*1.8))+'k','-bufsize',str(k*3)+'k','-passlogfile',passes,
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv']
    ffmpeg([*args,'-pass','1','-an','-f','null','-'])
    ffmpeg([*args,'-pass','2','-map','0:a:0','-c:a','copy','-movflags','+faststart',dest])
    with av.open(str(dest)) as c,av.open(str(src))as base:
        v=c.streams.video[0];a=c.streams.audio[0]
        assert v.average_rate==30 and abs(v.frames*2-base.streams.video[0].frames)<=1 and v.width==1280 and v.height==720
        assert a.codec_context.name=='aac' and a.rate==SOUND
        assert abs(float(v.duration*v.time_base)-float(a.duration*a.time_base))<.025
        stats=dict(name=dest.name,source=src.name,frames=v.frames,rate=30,bytes=dest.stat().st_size,sha256=sha(dest))
        dump(REPORTS/(name+'-preview.json'),stats)
        print(stats,flush=True)
if __name__=='__main__':
    make('exit','exit',4100)
    make('both','lap',3200)
    make('limit','limit',3800)
