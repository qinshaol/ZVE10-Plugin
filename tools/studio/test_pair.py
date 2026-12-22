from pathlib import Path
from tempfile import TemporaryDirectory
import json,subprocess
from pair import create
with TemporaryDirectory() as td:
    root=Path(td)
    for fps,audio in ((25,True),(30,False),(50,True)):
        src=root/f'C00{fps}.MP4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'testsrc2=size=320x180:duration=6:rate={fps}',
          *(['-f','lavfi','-i','sine=duration=6:frequency=220'] if audio else []),
          '-c:v','libx264','-c:a','aac',src],check=True)
        out=root/f'测试 {fps}'
        create(src,out,[3000])
        report=json.loads(next(out.glob('*/verification.json')).read_text())
        assert report['metadataVerified'] and report['audio']==audio and report['frames']==3*fps
        assert len(list(out.glob('*/Apple/*')))==2
        assert abs(report['coverTime']-1.5)<=.5/fps+1e-6
        print('PASS',fps, audio)
