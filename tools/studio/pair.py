"""Build paired JPG/MOV resources from Live Lab clips. Requires a paired import on Apple."""
from pathlib import Path
import subprocess, json, tempfile, uuid, sys, argparse, shutil
from portable_live_photo.apple import write_live_jpeg, write_live_mov, inspect_live_jpeg, inspect_live_mov
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'live_lab'))
from export_live import export, ffmpeg, probe

def pair(folder):
    clip=folder/'motion.mp4'
    stream,duration,audio=probe(clip)
    frames=int(stream['nb_frames'])
    frame=frames//2
    when=frame*duration/frames
    ident=str(uuid.uuid4()).upper()
    dest=folder/'Apple'
    if dest.exists(): raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=folder) as td:
        root=Path(td)
        out=root/'Apple'
        out.mkdir()
        name='LIVE_'+ident[:8]
        jpg,mov=out/(name+'.JPG'),out/(name+'.MOV')
        # Read the exact encoded key frame instead of rounding a seek to 1.5 seconds.
        ffmpeg('-i',clip,'-vf',f'select=eq(n\\,{frame})','-frames:v','1','-q:v','2',root/'still.jpg')
        ffmpeg('-i',clip,'-map','0:v:0','-map','0:a:0?','-map_metadata','-1',
               '-c','copy','-movie_timescale','60000',root/'base.mov')
        write_live_jpeg(root/'still.jpg',jpg,ident)
        write_live_mov(root/'base.mov',mov,ident,when,duration,frames/duration)
        info=inspect_live_mov(mov)
        check,seconds,sound=probe(mov)
        packets=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','d',
                '-show_packets','-show_entries','packet=pts_time,size','-of','json',str(mov)]))['packets']
        if (info.asset_id!=ident or inspect_live_jpeg(jpg)!=ident or abs(info.still_time-when)>.0001
              or abs(duration-seconds)>.002 or int(check['nb_frames'])!=frames or sound!=audio
              or len(packets)!=1 or abs(float(packets[0]['pts_time'])-when)>.001):
            raise ValueError('配对信息或音视频校验失败')
        ffmpeg('-i',mov,'-map','0:v','-map','0:a?','-f','null','-')
        report={'id':ident,'coverTime':when,'duration':seconds,'frames':frames,
                'audio':audio,'metadataVerified':True,'photoKit':'not_tested'}
        (root/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        out.rename(dest)
        (root/'verification.json').rename(folder/'verification.json')
        return report

def create(src,dest,marks=None,sidecar=None,offset=0):
    export(src,dest,marks,sidecar,offset)
    for folder in sorted(Path(dest).iterdir()):
        if folder.is_dir(): print(folder.name,pair(folder))
    return dest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path)
    a=p.add_mutually_exclusive_group(required=True)
    a.add_argument('--mark-ms',action='append',type=int)
    a.add_argument('--sidecar',type=Path)
    p.add_argument('--offset-ms',type=int,default=0)
    p.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args()
    create(args.video,args.output_dir,args.mark_ms,args.sidecar,args.offset_ms)
