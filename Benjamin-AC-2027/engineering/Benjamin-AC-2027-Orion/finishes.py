"""Paint and trim for the Benjamin 27 skin. Everything is baked at build time."""
import math,struct
from io import BytesIO
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import kn5

# The bottom of the texture is the nose tip. The car number reads from the front.
BLACK='#15171a'
CARBON='#202326'
WHITE='#edeae3'
EMBER='#b63704'
HOT='#d84b06'
DARK='#812706'
GREY='#757a7e'

# One atlas for all small painted/mechanical parts. Also used on moving subtrees.
PALETTE={
    'graphite':'#232529','tubing':'#292d35','rubber':'#141516','suede':'#1c1c1e',
    'silver':'#9fa4a8','aluminum':'#757c82','piston':'#cdcaca','titanium':'#494947',
    'brass':'#d08115','black':'#0d0e11','rim':'#404142','bronze':'#685952',
    'orange':EMBER,'strap':'#b4240a','red':'#b20b06','cyan':'#098ca8',
    'ivory':WHITE,'button':'#d7d6c9','spring':'#132235','amber':HOT,
    'suit':'#952305','sleeve':'#a82b06','leather':'#532115','cuff':'#d36217',
    'helmet':'#efefec','smoke':'#102532','belt':'#171821','pad':'#191a1d',
    'accent':'#009c90','platinum':'#939296','front':'#424945','egold':'#ffae25',
}

def ddsmip(im):
    """A complete BC1 or BGRA8 mip chain helps limit aliasing in the distance."""
    bc1=im.width>=256 and im.height>=192
    a=im.convert('RGB' if bc1 else 'RGBA');b=BytesIO()
    if bc1:a.save(b,format='DDS',pixel_format='DXT1')
    else:a.save(b,format='DDS')
    hdr=bytearray(b.getvalue()[:128])
    n=int(math.log2(max(a.size)))+1
    struct.pack_into('<I',hdr,8,0xa1007 if bc1 else 0x2100f)
    if bc1:struct.pack_into('<I',hdr,20,a.width*a.height//2)
    struct.pack_into('<I',hdr,28,n)
    struct.pack_into('<I',hdr,108,0x401008)
    for j in range(n):
        if bc1:
            buf=BytesIO();a.save(buf,format='DDS',pixel_format='DXT1')
            hdr+=buf.getvalue()[128:]
        else:hdr+=a.tobytes('raw','BGRA')
        if j+1<n:a=a.resize(tuple(max(1,x//2) for x in a.size),Image.Resampling.LANCZOS)
    return bytes(hdr)


def ink(im,txt,box,color=WHITE,face='arialbd.ttf',slant=.0):
    # Text mapped to its actual ink bounding rectangle.
    x,y,r,b=box
    try:font=ImageFont.truetype(face,290)
    except OSError:font=kn5.font(290)
    l,t,w,h=font.getbbox(txt)
    mask=Image.new('L',(w-l+12,h-t+12))
    ImageDraw.Draw(mask).text((6-l,6-t),txt,font=font,fill=255)
    mask=mask.crop(mask.getbbox())
    if slant:
        extra=round(slant*mask.height)
        mask=mask.transform((mask.width+extra,mask.height),Image.Transform.AFFINE,(1,slant,-extra,0,1,0),Image.Resampling.BICUBIC)
    im.paste(color,box,mask.resize((r-x,b-y),Image.Resampling.LANCZOS))


def weave(dims=(128,128),base=(34,36,40),amount=1.):
    w,h=dims
    y,x=np.mgrid[0:h,0:w]
    a=(x+y)%8
    b=(x-y)%8
    g=(((x+y)//8-(x-y)//8)%4<2)
    lum=np.where(g,np.sin(a*np.pi/8)*5.,np.sin(b*np.pi/8)*3.)-2.
    return Image.fromarray(np.clip(base+lum[:,:,None]*amount,0,255).astype('uint8'))


def atlas():
    tex=Image.new('RGB',(256,128))
    draw=ImageDraw.Draw(tex)
    for k,c in enumerate(PALETTE.values()):
        x,y=k%8*32,k//8*32
        draw.rectangle((x,y,x+31,y+31),fill=c)
    return tex


def uv_atlas(name,n):
    k=list(PALETTE).index(name)
    return np.tile([(k%8+.5)/8,(k//8+.5)/4],(n,1))


def nose():
    # 0.50 m x 1.05 m. Orange spear, white pinlines and an oval over the near end.
    img=weave((512,1024),(35,37,40),1.2)
    d=ImageDraw.Draw(img)
    for s in (-1,1):
        def poly(a,c):d.polygon([(256+s*x,y) for x,y in a],c)
        poly([(212,20),(193,645),(151,872),(122,989),(146,1010),(249,609),(245,35)],WHITE)
        poly([(218,20),(201,635),(164,858),(133,990),(152,986),(251,634),(250,27)],EMBER)
        poly([(188,47),(178,305),(165,346),(183,137)],HOT)
    for y,s,h in ((365,169,300),(615,141,250)):
        d.polygon([(256-s,y+147),(256,y-56),(256+s,y+147),(256,y+h)],WHITE)
        d.polygon([(256-s+9,y+144),(256,y-44),(256+s-9,y+144),(256,y+h-9)],EMBER)
        d.polygon([(256-s+12,y+145),(256,y+62),(256+s-12,y+145),(256,y+h-14)],BLACK)
    d.polygon([(256,590),(302,652),(256,716),(210,652)],WHITE)
    d.polygon([(256,596),(297,653),(256,709),(215,653)],EMBER)
    d.polygon([(256,596),(296,652),(256,682),(216,652)],HOT)
    d.ellipse((57,68,455,433),fill=EMBER)
    d.ellipse((61,72,451,429),fill=WHITE)
    ink(img,'27',(129,141,375,358),BLACK,'arialbd.ttf',.16)
    ink(img,'L H R e',(198,100,316,125),DARK,'arialbd.ttf')
    ink(img,'TEXAS',(159,810,353,854),WHITE,'ARIALNB.TTF',.14)
    d.line((159,868,353,868),fill=EMBER,width=5)
    return img


def flank():
    # Each side has its own correctly oriented lettering and inward-facing sweep.
    result=Image.new('RGB',(1024,1024))
    for i in (0,1):
        img=weave((1024,512),(29,31,34),.90)
        d=ImageDraw.Draw(img)
        d.polygon([(0,256),(296,318),(574,356),(825,383),(1024,423),(1024,512),(0,512)],EMBER)
        d.polygon([(0,255),(150,284),(436,337),(742,370),(1024,419),(904,413),(419,361),(0,282)],WHITE)
        d.polygon([(1024,216),(777,186),(524,137),(327,143),(142,160),(305,92),(540,114),(798,170),(1024,189)],EMBER)
        d.polygon([(1024,239),(764,199),(532,144),(283,135),(532,137),(780,189),(1024,223)],WHITE)
        d.polygon([(131,182),(283,174),(398,197),(505,252),(404,214),(314,197)],WHITE)
        d.polygon([(176,193),(326,205),(452,252),(352,237)],EMBER)
        # Keep an unbroken carbon collar around the rounded tip. End the
        # pinstripe before the UV change from side to top and undertray.
        collar=Image.new('L',img.size)
        ImageDraw.Draw(collar).polygon([(0,0),(42,0),(110,512),(0,512)],255)
        img.paste(weave((1024,512),(34,36,39),.94),(0,0),collar)
        d.line([(73,240),(91,376)],fill=WHITE,width=5)
        if i:img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        left,right=(603,839) if not i else (185,421)
        ink(img,'LONGHORN',(left,229,right,282),WHITE,'ARIALNB.TTF',.13)
        ink(img,'R A C I N G    E L E C T R I C',(left+1,295,right-3,315),WHITE,'arialbd.ttf',.12)
        left,right=(642,766) if not i else (258,382)
        ink(img,'B E N J A M I N',(left,401,right,421),WHITE,'arialbd.ttf',.09)
        result.paste(img,(0,512*i))
    return result


def smaller_plate(front):
    img=weave((512,192 if front else 384),(26,28,31),.80)
    d=ImageDraw.Draw(img)
    h=img.height
    d.polygon([(0,h*.67),(512,h*.95),(512,h),(0,h)],EMBER)
    d.polygon([(0,h*.62),(512,h*.91),(512,h*.96),(0,h*.67)],WHITE)
    if front:
        ink(img,'L H R e',(183,71,329,109),WHITE,'ARIALNB.TTF',.17)
        img=img.resize((512,256),Image.Resampling.LANCZOS)
    else:
        ink(img,'TEXAS',(122,201,390,244),WHITE,'ARIALNB.TTF',.13)
        img=img.resize((512,256),Image.Resampling.LANCZOS)
    return img


def helmet():
    tex=Image.new('RGB',(512,256),'#d2d2ce')
    d=ImageDraw.Draw(tex)
    d.polygon([(0,12),(190,39),(256,33),(328,39),(512,12),(512,51),(296,67),(256,71),(190,67),(0,51)],EMBER)
    d.line([(0,53),(256,76),(512,53)],fill=BLACK,width=5)
    d.polygon([(0,156),(181,166),(215,188),(256,201),(300,188),(331,166),(512,156),(512,201),(356,205),(256,242),(160,205),(0,201)],EMBER)
    d.line([(0,150),(168,162),(256,198),(344,162),(512,150)],fill=BLACK,width=5)
    d.rounded_rectangle((121,71,391,158),radius=24,fill='#101115')
    d.rounded_rectangle((126,83,386,153),radius=25,fill='#102536')
    d.line([(150,88),(362,88)],fill='#3a5261',width=3)
    ink(tex,'T E X A S',(226,72,286,81),WHITE,'arialbd.ttf')
    d.rounded_rectangle((232,180,280,189),radius=3,fill=BLACK)
    return tex


def plate():
    img=weave((512,512),(28,29,32),1.15)
    d=ImageDraw.Draw(img)
    d.polygon([(0,15),(389,0),(0,268)],EMBER)
    d.polygon([(0,25),(374,0),(0,230)],HOT)
    d.polygon([(0,250),(451,0),(490,0),(0,268)],WHITE)
    d.polygon([(0,428),(187,380),(511,285),(511,511),(0,511)],EMBER)
    d.polygon([(0,437),(330,340),(511,250),(511,275),(325,351),(0,444)],WHITE)
    d.ellipse((95,87,428,386),fill=WHITE)
    ink(img,'27',(147,149,377,323),BLACK,'arialbd.ttf',.14)
    ink(img,'L H R e',(216,112,310,136),DARK)
    return img


def wing():
    img=weave((1024,256),(34,35,37),1.3)
    d=ImageDraw.Draw(img)
    d.polygon([(0,0),(182,0),(28,256),(0,256)],EMBER)
    d.polygon([(1024,0),(982,0),(853,256),(1024,256)],EMBER)
    d.line([(202,0),(49,256)],fill=WHITE,width=10)
    d.line([(963,0),(834,256)],fill=WHITE,width=10)
    ink(img,'T E X A S',(212,49,812,200),WHITE,'ARIALNB.TTF',.17)
    return img


def sidewall():
    tex=Image.new('RGB',(512,512),'#1b1c1e')
    d=ImageDraw.Draw(tex)
    # Rings follow the measured tire profile. The central area is unused.
    for r,c in [(242,'#393939'),(236,'#181818'),(200,'#343434'),(179,'#141414'),(172,'#353535')]:
        d.ellipse((256-r,256-r,256+r,256+r),outline=c,width=2)
    for letter,angle in zip('Hoosier',np.linspace(-28,28,7)):
        tile=Image.new('L',(52,52))
        font=kn5.font(37)
        d2=ImageDraw.Draw(tile)
        d2.text((26,23),letter,font=font,fill=255,anchor='mm')
        a=math.radians(angle)
        x,y=round(256+207*math.sin(a)),round(256-207*math.cos(a))
        tex.paste('#b9b7b0',(x-26,y-26),tile.rotate(-angle,resample=Image.Resampling.BICUBIC))
    ink(tex,'R 2 0',(219,445,293,466),'#c6c1b5','arialbd.ttf')
    d.rectangle((40,254,68,260),fill='#b99337')
    d.ellipse((447,251,461,265),fill='#993a11')
    return tex


def screen():
    tex=Image.new('RGB',(512,256),'#0e151a')
    ink(tex,'B E N J A M I N',(74,92,438,157))
    return tex


def materials(scene,lod):
    kn5.image_bytes=ddsmip
    scene.material('trim',atlas(),.36,.235,.065,30)
    scene.material('alloy',atlas(),.345,.24,.205,42)
    scene.material('fabric',atlas(),.33,.20,.022,15)
    scene.material('glass',atlas(),.27,.21,.29,48)
    for n,img,sp in [('top',nose(),.105),('side',flank(),.105),('plate',plate(),.115),
                     ('blade',wing(),.078),('carbon',weave((128,128),(27,29,32),.88),.068),('sidewall',sidewall(),.012),
                     ('helmet',helmet(),.215),('frontPlate',smaller_plate(True),.076),('podPlate',smaller_plate(False),.076)]:
        if lod:
            scale=2**lod
            img=img.resize((img.width//scale,img.height//scale),Image.Resampling.LANCZOS)
        scene.material(n,img,.335,.153 if n=='sidewall' else .21,sp,38)
    scene.material('mirror','#1c2635',.42,.15,.02)
    scene.material('dash',screen() if not lod else '#162227',.63,.34,.012,18,emit=.42)
    scene.material('light','#701506',.38,.42,.09,22)
