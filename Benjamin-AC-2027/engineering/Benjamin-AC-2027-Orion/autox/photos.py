"""Take native game stills directly from each HD capture at known times."""
from footage import *
from PIL import Image

PLATES=(
 ('front','beauty07',46.18,'Through the gate'),
 ('cockpit','cab07',5.34,'First right from the cockpit'),
 ('chase','tail07b',69.38,'Through the final slalom'),
 ('apex','beauty07',41.27,'Inside rear under power'),
 ('overhead','beauty07',68.58,'Braking for the direction change'),
 ('rear','beauty07',23.39,'On the return leg'))
def build():
    takes={}
    specs={}
    for stem,take,t,cap in PLATES:
        if take not in takes:takes[take]=Clip(take)
        u=takes[take]
        dst='Benjamin-'+stem
        stamp=u.still(t,dst)
        with Image.open(MEDIA/(dst+'.jpg'))as img:
            assert img.size==(2560,1440)
        when=float(u.ts[u.index(t)])
        specs[stem]=dict(capture=take,caption=cap,video_s=number(t+.8),game_ms=number(stamp),
                        measured_launch_s=number(when),sha256=sha(MEDIA/(dst+'.jpg')))
    dump(REPORTS/'stills.json',specs)
    print(len(specs),'native 1440p stills')
if __name__=='__main__':build()
