"""Capture only the AC framebuffer through CSP's D3D11 shared canvases.
No injection or whole-desktop recording. Keep each image's simulation timestamp.
"""
from pathlib import Path
from session_drive import TMP,s
import ctypes as ct, threading,os,time
from fractions import Fraction
import numpy as np
import psutil,av

def checked(value,name):
    if value:raise RuntimeError('%s returned HRESULT %08X'%(name,int(value)&0xffffffff))

class Stream:
    def __init__(self,r,p,pid,opt):
        self.r,self.p,self.pid,self.opt=r,p,pid,opt
        self.api=ct.CDLL(str(TMP/'build/B27Record.dll'))
        self.api.initFrame.argtypes=[ct.c_void_p,ct.c_uint,ct.c_uint,ct.c_uint]
        self.api.readFrame.argtypes=[ct.c_uint,ct.c_void_p,ct.c_uint,ct.c_uint]
        self.api.beginSound.argtypes=[ct.c_uint32,ct.c_wchar_p,ct.c_wchar_p]
        self.api.finishSound.argtypes=[]
        self.api.shutdownFrame.restype=None
        self.running=False
        self.have_audio=False
        self.error=None;self.frames=[];self.frame_lost=0
        self.worker=None
        self.rate=int(os.getenv('BH_RATE','60'))
    def start(self):
        proc=psutil.Process(self.pid)
        assert proc.ppid()==os.getpid()
        assert Path(proc.exe()).resolve()==(s.GAME/'acs.exe').resolve()
        assert self.pid==s.read()['pid']
        p=self.p
        try:
            p[128]=self.rate;p[121]=1
            until=time.perf_counter()+4
            while int(p[124])!=12:
                if time.perf_counter()>until or p[121]<0:
                    raise RuntimeError('No shared texture: '+str(p[120:132]))
                time.sleep(.005)
            self.w,self.h=map(int,p[122:124])
            assert self.w==int(os.environ['BB_WIDTH']) and self.h==int(os.environ['BB_HEIGHT'])
            handles=np.array([int(p[50000+j*2])+65536*int(p[50001+j*2]) for j in range(12)],dtype=np.uint32)
            assert all(handles)
            checked(self.api.initFrame(handles.ctypes.data,12,self.w,self.h),'shared AC frames')
            print('D3D11',self.w,self.h,'at',self.rate,flush=True)
            if self.opt.sound:
                checked(self.api.beginSound(self.pid,str(self.r/'ac.pcm'),str(self.r/'audio.csv')),'AC process loopback')
                self.have_audio=True
            self.running=True
            self.worker=threading.Thread(target=self.record,name='CSP local AC video')
            self.worker.start()
            p[121]=2
            until=time.perf_counter()+5.
            while len(self.frames)<22:
                if self.error:raise RuntimeError(self.error)
                if time.perf_counter()>until:raise RuntimeError('No live frames')
                time.sleep(.01)
        except BaseException:
            self.finish()
            raise
    def record(self):
        try:
            with av.open(str(self.r/'render.mkv'),mode='w') as out:
                stream=out.add_stream('h264_nvenc',rate=self.rate)
                stream.width=self.w;stream.height=self.h;stream.pix_fmt='yuv420p'
                stream.codec_context.options=dict(preset='p4',tune='hq',rc='constqp',qp='11',bf='0',g='60',zerolatency='1')
                stream.codec_context.color_primaries=1
                stream.codec_context.color_trc=1
                stream.codec_context.colorspace=1
                stream.codec_context.color_range=1
                stream.codec_context.max_b_frames=0
                out.start_encoding()
                p=self.p;index=0;last_tick=-1
                convert=av.video.reformatter.VideoReformatter()
                while self.running or int(p[125])>index:
                    latest=int(p[125])
                    if latest<=index+(1 if self.running else 0):
                        time.sleep(.00045)
                        continue
                    if latest-index>=12:
                        self.frame_lost+=latest-index-10
                        index=latest-10
                    slot=index%12
                    k=50100+slot*8
                    row=p[k:k+8].astype(float)
                    if int(row[0])!=index+1:
                        time.sleep(.00035);continue
                    ready=time.perf_counter()
                    rgba=av.VideoFrame(self.w,self.h,'rgba')
                    plane=rgba.planes[0]
                    checked(self.api.readFrame(slot,plane.buffer_ptr,plane.line_size,self.h),'get frame')
                    if int(p[k])!=index+1:continue
                    index+=1
                    grabbed=time.perf_counter()
                    yuv=convert.reformat(rgba,format='yuv420p',dst_colorspace='ITU709',src_color_range=2,dst_color_range=1)
                    yuv.pts=len(self.frames)
                    yuv.time_base=Fraction(1,self.rate)
                    for packet in stream.encode(yuv):out.mux(packet)
                    self.frames.append([*row,ready,grabbed,time.perf_counter(),latest])
                    last_tick=int(row[3])
                for packet in stream.encode():out.mux(packet)
        except BaseException as ex:
            self.error=str(ex)
            print('Recording error',repr(ex),flush=True)
    def finish(self):
        self.p[121]=0
        self.running=False
        if self.worker:self.worker.join(8)
        if self.have_audio:
            self.have_audio=False
            checked(self.api.finishSound(),'finalize AC process audio')
        if self.worker and self.worker.is_alive():raise RuntimeError('Recording thread timed out')
        self.api.shutdownFrame()
        if len(self.frames)>2:
            a=np.asarray(self.frames)
            np.savetxt(self.r/'pictures.csv',a,fmt='%.12g',delimiter=',',
                  header='id,sim_ms,frame,tick,kmh,rpm,lap,steer,qpc_ready,qpc_grabbed,qpc_mux,latest',comments='')
            print('Captured',len(a),'missing/late',self.frame_lost,'time gaps',np.sum(np.diff(a[:,3])-1),
                'ms per frame, p50/95/99',np.round(np.percentile((a[:,10]-a[:,8])*1e3,[50,95,99]),2),flush=True)
        if self.error:raise RuntimeError(self.error)
