from pathlib import Path
import subprocess, sys, json, hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from export_live import export, probe
tmp=Path(sys.argv[1])
for rate, sound in [('25',True),('30000/1001',False),('50',False)]:
    src=tmp/'C0001.MP4'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','lavfi','-i',
        f'testsrc2=size=320x180:rate={rate}:duration=8',
        *(['-f','lavfi','-i','sine=duration=8:frequency=440'] if sound else []),
        '-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',src],check=True)
    digest=lambda:hashlib.sha256(src.read_bytes()).digest()
    before=digest()
    target=tmp/('成片 '+rate.replace('/','-'))
    meta=tmp/'C0001.JSN'
    export(src,target,sidecar=meta)
    assert len(list(target.iterdir()))==2
    for mark,folder in zip((2000,4100),sorted(target.iterdir())):
        manifest=json.loads((folder/'manifest.json').read_text())
        assert manifest['mark_ms']==mark and manifest['audio']==sound
        assert (folder/'cover.jpg').read_bytes()[:2]==b'\xff\xd8'
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',folder/'motion.mp4',
                        '-f','null','-'],check=True)
    print('PASS:', rate, sound, manifest['frames'], 'frames,',manifest['seconds'],'s')
    if rate=='25':
        export(src,tmp/'boundary',marks=[1500,6500])
        invalid=tmp/'wrong.json'
        invalid.write_text(meta.read_text().replace('C0001','C0099'))
        for out,kw in [(target,dict(marks=[2000])), (tmp/'bad',dict(sidecar=invalid)),
                       (tmp/'bad',dict(marks=[True])), (tmp/'bad',dict(marks=[1499])),
                       (tmp/'bad',dict(marks=[6501])), (tmp/'bad',dict(marks=[2000,2000]))]:
            try: export(src,out,**kw)
            except ValueError: pass
            else: raise AssertionError(kw)
        assert not (tmp/'bad').exists()
        assert len(list(target.iterdir()))==2
        print("PASS: boundary marks, wrong clip, bad marks and overwrite protection")
    assert digest()==before
