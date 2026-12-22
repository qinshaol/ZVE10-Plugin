from pathlib import Path
import hashlib, json, threading, subprocess, shutil
from types import SimpleNamespace
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image,ImageFilter
from select_photos import analyze,report
from prebuffer import Ring,write_clip
from transfer import Camera, CHUNK
from remote import Remote

def test_remote():
    state={"aperture":0,"shutterspeed":0,"iso":0};vals={"aperture":["f/2.8","f/1.8"],"shutterspeed":["1/250","1/125"],"iso":["100","400"]}
    fail=False
    def run(cmd,**kw):
        op=next(x for x in cmd if x.startswith("--") and x!="--port")
        s=""
        if op=="--auto-detect":s="Sony ZV-E10 (Control) usb:001,002\n"
        elif op=="--list-config":s="\n".join("/main/capture/"+k for k in state)
        elif op=="--get-config":
            key=cmd[-1].rsplit("/",1)[-1]
            s="Readonly: 0\nCurrent: "+vals[key][state[key]]+"\n"+ "\n".join(f"Choice: {i} {v}" for i,v in enumerate(vals[key]))
        elif op=="--set-config-index":
            key,i=cmd[-1].rsplit("/",1)[-1].split("=")
            if not(fail and key=="shutterspeed" and int(i)==1):state[key]=int(i)
        else:raise AssertionError(op)
        return SimpleNamespace(stdout=s)
    r=Remote(run=run);plan=r.plan(1.8,125,400)
    fail=True
    try:r.apply(plan)
    except RuntimeError:pass
    else:raise AssertionError("readback failure missed")
    assert all(v==0 for v in state.values())
    fail=False;r.apply(plan);assert all(v==1 for v in state.values())
    print("PASS: camera detection, actual choice index, readback and rollback (mock)")

def test_select(root):
    folder=root/'photos';folder.mkdir()
    rng=np.random.default_rng(5)
    arr=rng.integers(20,230,(320,480,3),dtype='uint8')
    img=Image.fromarray(arr);img.save(folder/'01.jpg')
    shutil.copyfile(folder/'01.jpg',folder/'02.jpg')
    img.filter(ImageFilter.GaussianBlur(8)).save(folder/'03.jpg')
    Image.new('RGB',img.size,(5,5,5)).save(folder/'04.jpg')
    Image.new('RGB',img.size,(250,250,250)).save(folder/'05.jpg')
    files=sorted(folder.iterdir())
    before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in files]
    rows=analyze(files)
    assert rows[0]['recommendation']=='组内优选' and rows[1]['recommendation']=='相似待选'
    assert '模糊' in str(rows[2]['reasons']) and '过暗' in str(rows[3]['reasons']) and '过亮' in str(rows[4]['reasons'])
    report(rows,root/'photos.html')
    assert before==[hashlib.sha256(p.read_bytes()).hexdigest() for p in files]
    print("PASS: selection, blur, darkness, highlights, duplicates, original files unchanged")

def test_ring(root):
    r=Ring(48,32,24)
    assert not r.mark()
    for i in range(36):assert r.push(bytes([i])*r.size) is None
    assert r.mark()
    assert not r.mark()
    result=None
    for i in range(36,72): result=r.push(bytes([i])*r.size)
    assert len(result)==72 and [f[0] for f in result]==list(range(72))
    path=root/'pre.mp4';write_clip(r,result,path)
    s=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames,duration','-of','json',str(path)]))['streams'][0]
    assert int(s['nb_frames'])==72 and float(s['duration'])==3
    try:Ring(1920,1080,60)
    except ValueError:pass
    else:raise AssertionError("memory budget")
    print("PASS: 36 pre + 36 post frames, 3-second video and memory bound")

def test_transfer(root):
    content=bytes(range(256))*5000
    item=dict(path="A:/DCIM/100MSDCF/DSC0001.JPG",name="DSC0001.JPG",size=len(content))
    class H(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):
            if urlsplit(self.path).path=="/api/media":
                body=json.dumps({"items":[] if "offset=1" in self.path else [item]}).encode()
                self.send_response(200);self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body);return
            a,b=map(int,self.headers["Range"].split("=")[1].split("-"));sample=content[a:b+1]
            self.send_response(206);self.send_header("Content-Range",f"bytes {a}-{b}/{len(content)}");self.send_header("ETag",'"mock"');self.send_header("Content-Length",str(len(sample)));self.end_headers()
            self.wfile.write(sample)
    server=ThreadingHTTPServer(("127.0.0.1",0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        c=Camera(f"http://127.0.0.1:{server.server_port}");assert c.media()==[item]
        out=root/'downloads';out.mkdir();target=out/(hashlib.sha256(item['path'].encode()).hexdigest()[:10]+"_"+item["name"])
        part=target.with_suffix(".JPG.part");meta=target.with_suffix(".JPG.json");n=CHUNK
        ident=dict(path=item["path"],size=len(content),head=hashlib.sha256(content[:n]).hexdigest(),tail=hashlib.sha256(content[-n:]).hexdigest(),etag='"mock"')
        part.write_bytes(content[:n+30]);meta.write_text(json.dumps({"identity":ident}))
        target2,msg=c.download(item,out);assert target2==target and target.read_bytes()==content and not part.exists()
        assert c.download(item,out)[1].startswith("跳过")
        target.write_bytes(b"wrong")
        try:c.download(item,out)
        except FileExistsError:pass
        else:raise AssertionError("overwrote existing file")
        print("PASS: paginated gallery, HTTP Range resume, sample validation and duplicate skip")
    finally:server.shutdown();server.server_close()

if __name__=="__main__":
    test_remote()
    with TemporaryDirectory() as td:
        root=Path(td);test_select(root);test_ring(root);test_transfer(root)
