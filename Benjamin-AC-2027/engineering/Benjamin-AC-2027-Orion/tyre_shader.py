"""Add the native AC tyre shader to our own generated KN5s only.

The shared Benjamin KN5 writer emits one diffuse texture per material.
Repack just the sidewall material, leaving every vertex and node unchanged.
Texture order and property names follow the installed system/shaders/ksTyres documentation.
"""
from struct import pack,unpack_from
import numpy as np
from PIL import Image
from finishes import sidewall,ddsmip

def blurred():
    """Average a full rotation in linear intensity. Retain the molded sidewall bands."""
    px=np.asarray(sidewall()).astype(float)/255
    def radial(size):
        x=(np.arange(size)+.5)/size-.5
        return np.hypot(x[:,None],x[None,:])*512
    ring=radial(512).round().astype(int).ravel()
    n=np.bincount(ring)
    rgb=np.array([np.bincount(ring,(z.ravel()**2.2))/np.maximum(n,1) for z in px.transpose(2,0,1)]).T
    r=radial(256)
    result=np.dstack([np.interp(r,np.arange(len(rgb)),c) for c in rgb.T])
    return Image.fromarray(np.round(result**(1/2.2)*255).astype('u1'))

def bind(path,lod):
    def word(v):return pack('<i',v)
    def label(s):return word(len(s))+s.encode('ascii')
    def entry(k,b):return word(1)+label(k)+word(len(b))+b
    raw=path.read_bytes()
    prefix=b'sc6969'+word(5)
    assert raw.startswith(prefix)
    first=len(prefix)
    ntex,=unpack_from('<i',raw,first)
    assert 1<=ntex<=32
    # The new textures follow the count. Existing material order stays unchanged.
    extra=entry('rubber_normal.dds',ddsmip(Image.new('RGB',(8,8),(128,128,255))))
    extra+=entry('rubber_dirt.dds',ddsmip(Image.new('RGB',(8,8),(62,56,46))))
    rot=blurred()
    if lod:rot=rot.resize((64,64),Image.Resampling.LANCZOS)
    extra+=entry('rubber_blur.dds',ddsmip(rot))
    raw=prefix+word(ntex+3)+extra+raw[first+4:]
    target=label('sidewall')+label('ksPerPixel')+bytes(6)+word(6)
    res=word(1)+label('txDiffuse')+word(0)+label('sidewall.dds')
    assert raw.count(target)==raw.count(res)==1
    j=raw.index(target)
    k=raw.index(res,j)
    props=raw[j+len(target):k]
    extras={'blurLevel':0.,'dirtyLevel':0.,'fresnelC':.012,'fresnelEXP':5.,'isAdditive':0.,'fresnelMaxLevel':.035}
    extra_props=b''.join(label(p)+pack('<f',v)+bytes(36) for p,v in extras.items())
    maps=[('txDiffuse','sidewall'),('txNormal','rubber_normal'),('txDirty','rubber_dirt'),
          ('txBlur','rubber_blur'),('txNormalBlur','rubber_normal')]
    bindings=b''.join(label(t)+word(i)+label(k+'.dds') for i,(t,k) in enumerate(maps))
    block=label('sidewall')+label('ksTyres')+bytes(6)+word(6+len(extras))+props+extra_props+word(len(maps))+bindings
    path.write_bytes(raw[:j]+block+raw[k+len(res):])
