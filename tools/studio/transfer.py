"""Download selected camera media over the existing HTTP gallery. Camera is read-only."""
import argparse, hashlib, http.client, ipaddress, json, os, re, time
from pathlib import Path
from urllib.parse import urlencode, urlsplit

CHUNK=256*1024
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Camera:
    def __init__(self,url):
        u=urlsplit(url)
        # Accept explicit RFC1918/loopback IP; no DNS, redirects, proxy or external hosts.
        addr=ipaddress.ip_address(u.hostname or "")
        if u.scheme!="http" or u.username or u.password or u.path not in ("","/") or u.query or u.fragment or not any(addr in ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.0/8")):
            raise ValueError("仅支持明确的局域网相机 HTTP IPv4 地址")
        self.host=str(addr);self.port=u.port or 80
    def get(self,path,headers=None):
        c=http.client.HTTPConnection(self.host,self.port,timeout=20)
        try:
            c.request('GET',path,headers=headers or {})
            return c,c.getresponse()
        except BaseException:
            c.close();raise
    def media(self,kind="jpg"):
        result=[];seen=set()
        for _ in range(1000):
            c,r=self.get("/api/media?"+urlencode(dict(type=kind,offset=len(result),limit=40,rescan=0)))
            try:
                if r.status!=200:raise ValueError(f"列表 HTTP {r.status}")
                body=r.read(2**20+1)
                if len(body)>2**20:raise ValueError("列表过大")
                items=json.loads(body)["items"]
            finally:c.close()
            if not items:return result
            for it in items:
                path=it["path"]
                if path in seen:raise ValueError("列表在传输期间变化，请停止拍摄后重试")
                seen.add(path);result.append(it)
        raise ValueError("相机列表过大")
    def url(self,it):return "/api/file?"+urlencode({"path":it["path"],"dl":1})
    def sample(self,it,start,end):
        c,r=self.get(self.url(it),{"Range":f"bytes={start}-{end}"})
        try:
            if r.status!=206 or r.getheader("Content-Range")!=f"bytes {start}-{end}/{it['size']}":
                raise ValueError("相机 Range 响应不符合当前文件")
            data=r.read(end-start+2)
            if len(data)!=end-start+1:raise IOError("样本读取中断")
            return hashlib.sha256(data).hexdigest(),r.getheader("ETag")
        finally:c.close()
    def download(self,it,out):
        size=int(it["size"])
        if not 0<size<=2**40: raise ValueError("文件长度无效")
        remote=it["path"]
        name=remote.replace("\\","/").rsplit("/",1)[-1]
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}\.(?i:jpg|jpeg|arw|mp4)",name):raise ValueError("不支持的媒体名")
        target=out/(hashlib.sha256(remote.encode()).hexdigest()[:10]+"_"+name)
        part=target.with_suffix(target.suffix+".part");meta=target.with_suffix(target.suffix+".json")
        if any(p.is_symlink() for p in (target,part,meta)):raise ValueError("不跟随符号链接")
        span=min(CHUNK,size)
        head,etag=self.sample(it,0,span-1);tail,etag2=self.sample(it,size-span,size-1)
        if not etag or etag!=etag2:raise ValueError("传输期间文件变化")
        ident=dict(path=remote,size=size,head=head,tail=tail,etag=etag)
        old=json.loads(meta.read_text()) if meta.exists() else {}
        if target.exists():
            if old.get("identity")==ident and old.get("sha256")==sha(target) and target.stat().st_size==size:
                return target,"跳过已核对文件"
            raise FileExistsError(f"同名目标不匹配，保留原文件: {target}")
        if part.exists() and (old.get("identity")!=ident or part.stat().st_size>size):
            raise ValueError("旧续传文件与当前相机文件不符，请使用新目录")
        if not part.exists():
            with meta.open('x',encoding='utf-8') as f:json.dump(dict(identity=ident),f)
            part.touch(exist_ok=False)
        start=part.stat().st_size
        # Check the boundary of any retained partial download.
        if start:
            n=min(start,CHUNK)
            with part.open('rb') as f:f.seek(start-n);local=hashlib.sha256(f.read(n)).hexdigest()
            if self.sample(it,start-n,start-1)[0]!=local:raise ValueError("续传边界校验失败")
        for attempt in range(4):
            start=part.stat().st_size
            if start==size:break
            try:
                c,r=self.get(self.url(it),{"Range":f"bytes={start}-{size-1}"})
                try:
                    if r.status!=206 or r.getheader('Content-Range')!=f"bytes {start}-{size-1}/{size}" or r.getheader("ETag")!=etag:
                        raise ValueError("续传响应不匹配")
                    with part.open('ab') as f:
                        while True:
                            data=r.read(min(CHUNK,size-f.tell()))
                            if not data:break
                            f.write(data)
                    if part.stat().st_size!=size:raise IOError("下载中断")
                finally:c.close()
            except (OSError,http.client.HTTPException):
                if attempt==3:raise
                time.sleep(0.3*(attempt+1))
        if part.stat().st_size!=size or self.sample(it,size-span,size-1)!=(tail,etag) or self.sample(it,0,span-1)!=(head,etag):
            raise ValueError("最终文件验证失败")
        with part.open('rb') as f:
            if hashlib.sha256(f.read(span)).hexdigest()!=head:raise ValueError("文件头不一致")
            f.seek(size-span)
            if hashlib.sha256(f.read(span)).hexdigest()!=tail:raise ValueError("文件尾不一致")
        digest=sha(part)
        if target.exists():raise FileExistsError(target)
        # Keep source and partial safe on failure. Directory must be used by one process.
        part.rename(target)
        meta.write_text(json.dumps(dict(identity=ident,sha256=digest),indent=2),encoding='utf-8')
        return target,"下载完成"
def main():
    p=argparse.ArgumentParser();p.add_argument("url");p.add_argument("--type",choices=["jpg","arw","mp4"],default="jpg");p.add_argument("--out",type=Path,required=True);p.add_argument("--all",action="store_true");p.add_argument("--name",action="append")
    a=p.parse_args();camera=Camera(a.url);items=camera.media(a.type)
    if not a.all and not a.name:
        for it in items:print(it["name"],it["path"],it["size"])
        return
    a.out.mkdir(parents=True,exist_ok=True)
    for it in items:
        if a.all or it["name"] in a.name:print(*camera.download(it,a.out))
if __name__=="__main__":main()
