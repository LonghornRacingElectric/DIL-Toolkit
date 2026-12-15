"""A small MP4 copy of the HD edit for sending or watching on a phone."""
from timeline import *

def build():
    src=MEDIA/'Benjamin-Magione.mp4'
    out=MEDIA/'Benjamin-preview.mp4'
    passes=TEMP/'preview-rate'
    args=['-y','-threads','6','-i',src,'-map','0:v:0',
        '-vf','fps=30,scale=1280:720:flags=lanczos:in_range=tv:out_range=tv',
        '-c:v','libx264','-threads','10','-profile:v','high','-level:v','4.0',
        '-g','60','-pix_fmt','yuv420p','-preset','medium','-b:v','3450k',
        '-maxrate','5500k','-bufsize','10000k','-passlogfile',passes,
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv']
    ffmpeg([*args,'-pass','1','-an','-f','null','-'])
    ffmpeg([*args,'-pass','2','-map','0:a:0','-c:a','copy','-movflags','+faststart',out])
    with av.open(str(out)) as c:
        v=c.streams.video[0];a=c.streams.audio[0]
        assert v.average_rate==30 and v.frames==1531 and v.width==1280 and v.height==720
        assert a.codec_context.name=='aac' and a.rate==SOUND
        assert abs(float(v.duration*v.time_base)-float(a.duration*a.time_base))<.025
    print(out.name,out.stat().st_size,'bytes',sha(out))
if __name__=='__main__':build()
