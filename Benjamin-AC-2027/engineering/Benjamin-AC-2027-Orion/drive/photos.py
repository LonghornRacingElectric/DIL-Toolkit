"""Extract stills from a fresh capture, using time from pedal launch."""
import sys
from cut import Take, photo

def build(cockpit,chase,exterior):
    a,b,c=(Take(v,False) for v in (cockpit,chase,exterior))
    if any(t.archived for t in (a,b,c)):
        raise ValueError('Keep the original native-resolution stills. Run this on a fresh capture.')
    for sec,name in ((-.45,'front'),(44.2,'turn'),(8.2,'detail'),(37.25,'overhead')):
        photo(c,sec,'Benjamin-'+name)
    photo(a,34.85,'Benjamin-cockpit')
    photo(b,11.82,'Benjamin-chase')

if __name__=='__main__':build(*sys.argv[1:])
