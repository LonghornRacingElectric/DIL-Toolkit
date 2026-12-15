"""Export direct AC screenshots and create a skin swatch using our UV artwork."""
from cad import HERE,TMP
from finishes import plate
from PIL import Image
import sys

def export(session):
    out=HERE/'media'
    out.mkdir(exist_ok=True)
    for name,source in [('preview','front'),('Benjamin','front'),('cockpit','running'),('side','fullside'),('rear','rear'),('from-the-hoop','hoop')]:
        raw=session/(source+'.png')
        with Image.open(raw) as shot:
            assert shot.width>=1600 and shot.width*9==16*shot.height
            pic=shot.convert('RGB')
            if name=='preview':
                pic=pic.resize((1600,900),Image.Resampling.LANCZOS)
            pic.save(out/(name+'.jpg'),quality=95,subsampling=0,optimize=True)
    plate().resize((128,128),Image.Resampling.LANCZOS).save(out/'livery.png',optimize=True)

if __name__=='__main__':export(TMP/'runs'/sys.argv[1])
