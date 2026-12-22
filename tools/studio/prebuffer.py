"""Host-only rolling capture from an FFmpeg input. No access to camera firmware or shutter."""
from collections import deque
from pathlib import Path
from threading import Thread, Lock
import argparse, subprocess, sys, time

class Ring:
    def __init__(self,width,height,fps,seconds=1.5):
        if not (2<=width<=1920 and 2<=height<=1080 and width%2==height%2==0 and fps in (24,30,60)):
            raise ValueError("supported even dimensions <=1920x1080, 24/30/60 fps")
        self.size=width*height*3
        self.half=round(fps*seconds)
        if 2*self.half*self.size>256*1024**2:raise ValueError("reduce resolution or fps (256 MiB memory cap)")
        self.fps=fps;self.width=width;self.height=height
        self.pre=deque(maxlen=self.half);self.clip=None;self.lock=Lock()
    def mark(self):
        with self.lock:
            if self.clip is not None or len(self.pre)!=self.half:return False
            self.clip=list(self.pre);return True
    def push(self,frame):
        if len(frame)!=self.size:raise ValueError("incomplete frame")
        with self.lock:
            self.pre.append(frame)
            if self.clip is None:return None
            self.clip.append(frame)
            if len(self.clip)==2*self.half:
                complete=self.clip;self.clip=None;return complete
        return None

def write_clip(ring,frames,path):
    with subprocess.Popen(["ffmpeg","-nostdin","-loglevel","error","-n","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{ring.width}x{ring.height}","-framerate",str(ring.fps),"-i","pipe:0","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(path)],stdin=subprocess.PIPE) as proc:
        for f in frames:proc.stdin.write(f)
        proc.stdin.close()
        if proc.wait()!=0:raise IOError("编码失败")

def run(src,out,width,height,fps,device):
    ring=Ring(width,height,fps)
    out.mkdir(parents=True,exist_ok=True)
    args=["ffmpeg","-nostdin","-loglevel","error"]
    if device:
        args+=(["-f","dshow","-i","video="+src] if sys.platform=="win32" else ["-f","v4l2","-i",src])
    else:args+=["-re","-i",str(Path(src).resolve(strict=True))]
    args+=["-map","0:v:0","-an","-vf",f"scale={width}:{height},fps={fps}","-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
    proc=subprocess.Popen(args,stdout=subprocess.PIPE)
    def input_loop():
        for line in sys.stdin:
            if line.strip().lower()=="q":proc.terminate();return
            print("正在保留前后片段" if ring.mark() else "缓存尚未就绪或正在记录",flush=True)
    Thread(target=input_loop,daemon=True).start()
    print("等待缓存就绪，回车标记，q 回车退出。只保留视频画面，无音频。",flush=True)
    try:
        count=0
        while True:
            frame=proc.stdout.read(ring.size)
            if len(frame)!=ring.size:break
            frames=ring.push(frame)
            if frames is not None:
                count+=1;name=out/f"pre_{time.time_ns()}_{count}.mp4"
                write_clip(ring,frames,name)
                print(name,flush=True)
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source");p.add_argument("--device",action="store_true");p.add_argument("--out",type=Path,required=True);p.add_argument("--width",type=int,default=640);p.add_argument("--height",type=int,default=360);p.add_argument("--fps",type=int,default=30)
    a=p.parse_args();run(a.source,a.out,a.width,a.height,a.fps,a.device)
