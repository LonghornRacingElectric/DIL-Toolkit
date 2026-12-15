"""Verify and extract the Orion onboard audio. Retain only GPS speed and fix quality."""
import hashlib, os, struct, subprocess, sys
from pathlib import Path
import av, imageio_ffmpeg
import numpy as np

HERE = Path(__file__).resolve().parent
SCRATCH = Path(os.getenv("OR_TMP", HERE.parent / "tmp/orion-ac-20261215"))
def clip_path(name,env):
    local = SCRATCH/'onboard'/name
    return Path(os.getenv(env,local if local.is_file() else Path.home()/'Downloads'/name))
CLIP = clip_path("GX010160.MP4","OR_CLIP")
UTA = clip_path("GX010157.MP4","OR_UTA")
SOURCE = 'Orion onboard GX010160.MP4'
DIGEST = '33cebd6b42e8575891cf0cf8bb78df5283f232ef2599145c28ef70db13b2a106'
UTA_SOURCE = 'Orion onboard GX010157.MP4'
UTA_DIGEST = '90a71892f7ea1eee3eca7fc476bced7057b66d7ed4d8e71d3ffd7f085d671e8b'
RATE = 48000


def fields(buf):
    off = 0
    while off + 8 <= len(buf):
        key, typ, stride, n = struct.unpack_from('>4scBH',buf,off)
        off += 8
        size = stride * n
        assert off + size <= len(buf)
        yield key, typ, buf[off:off+size]
        off += (size + 3) & ~3


def stream_data(buf):
    for k, typ, s in fields(buf):
        if k == b'DEVC':
            yield from stream_data(s)
        elif k == b'STRM':
            yield {k: (kind, x) for k,kind,x in fields(s)}


def speeds(path):
    chunks = []
    with av.open(str(path)) as video:
        meta = next(s for s in video.streams.data if 'GoPro MET' in s.metadata.get('handler_name',''))
        for packet in video.demux(meta):
            if not packet.size or packet.pts is None:
                continue
            for d in stream_data(bytes(packet)):
                if b'GPS5' not in d:
                    continue
                sc = np.frombuffer(d[b'SCAL'][1],dtype='>i4')
                fix = int.from_bytes(d[b'GPSF'][1],'big')
                speed = np.frombuffer(d[b'GPS5'][1],dtype='>i4').reshape(-1,5)[:,3]/sc[3]
                t = float(packet.time_base)*(packet.pts + packet.duration*np.arange(len(speed))/len(speed))
                chunks.append(np.c_[t,speed,np.full(len(t),fix)])
    return np.vstack(chunks)


def extract(clip=CLIP, digest=DIGEST, dest=SCRATCH):
    dest.mkdir(parents=True, exist_ok=True)
    with clip.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest() == digest
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-nostdin','-y','-i',str(clip),
                    '-vn','-map','0:a:0','-ac','2','-ar',str(RATE),'-c:a','pcm_f32le',
                    str(dest/'source.wav')],check=True)
    gps = speeds(clip)
    np.save(dest/'speed.npy',gps)
    print(len(gps), 'speed observations, GPS fix histogram',np.unique(gps[:,2],return_counts=True))
    print('2D speed range (m/s)',gps[:,1].min(),gps[:,1].max())

if __name__=='__main__':
    extract()
    extract(UTA,UTA_DIGEST,SCRATCH/'uta')
