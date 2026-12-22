"""Read-only JPEG/PNG analysis, with a review report; never delete or modify photos."""
import argparse, base64, hashlib, html, io, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

def assess(path):
    with Image.open(path) as im:
        im=ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((640,640))
        a=np.asarray(im.convert("L"),dtype=np.float32)
        if min(a.shape)<8: raise ValueError("image too small")
        lap=4*a[1:-1,1:-1]-a[:-2,1:-1]-a[2:,1:-1]-a[1:-1,:-2]-a[1:-1,2:]
        sharp=float(np.var(lap))
        low=float(np.mean(a<=8)); high=float(np.mean(a>=247)); mean=float(a.mean())
        small=np.asarray(im.convert("L").resize((9,8),Image.Resampling.LANCZOS),dtype=int)
        dh=sum(int(b)<<i for i,b in enumerate((small[:,1:]>small[:,:-1]).ravel()))
        im.thumbnail((320,320))
        buf=io.BytesIO(); im.save(buf,"JPEG",quality=80)
    with path.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    reasons=[]
    if sharp<35: reasons.append("细节较少，疑似模糊")
    if low>.55 or mean<28: reasons.append("疑似过暗")
    if high>.55 or mean>232: reasons.append("疑似过亮")
    score=round(65*min(1,np.log1p(sharp)/np.log1p(630))+35*(1-min(1,low+high)))
    return dict(name=path.name,sharp=round(sharp,1),dark=round(low,3),bright=round(high,3),
        mean=round(mean,1),score=score,reasons=reasons,hash=digest,dhash=dh,
        thumb=base64.b64encode(buf.getvalue()).decode(),recommendation="复核" if reasons else "候选")

def analyze(paths):
    rows=[]
    for p in paths:
        try: rows.append(assess(p))
        except (OSError,ValueError,Image.DecompressionBombError) as e:
            rows.append(dict(name=p.name,recommendation="读取失败",reasons=[str(e)],score=0))
    # Cluster only exact copies, or nearby names within a short ordered sequence with similar brightness.
    parents=list(range(len(rows)))
    def root(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]]; i=parents[i]
        return i
    seen={}
    for i,r in enumerate(rows):
        if "hash" not in r: continue
        if r["hash"] in seen: parents[root(i)]=root(seen[r["hash"]])
        seen[r["hash"]]=i
        for j in range(max(0,i-5),i):
            o=rows[j]
            if "dhash" not in o: continue
            if (r["dhash"]^o["dhash"]).bit_count()<=4 and abs(r["mean"]-o["mean"])<=12:
                parents[root(i)]=root(j)
    groups={}
    for i,r in enumerate(rows):
        if "hash" in r:groups.setdefault(root(i),[]).append(i)
    for group in groups.values():
        if len(group)<2:continue
        best=max(group,key=lambda i:(rows[i]["score"],-i))
        for i in group:
            rows[i]["group"]=rows[best]["name"]
            if i!=best:
                rows[i]["reasons"].append("内容相似，建议并排检查")
                rows[i]["recommendation"]="相似待选"
            elif not rows[i]["reasons"]:rows[i]["recommendation"]="组内优选"
    return rows

def report(rows,target):
    target=Path(target)
    cards=[]
    for r in sorted(rows,key=lambda x:-x["score"]):
        e=html.escape
        img=f'<img src="data:image/jpeg;base64,{r["thumb"]}" alt="">' if "thumb" in r else ''
        tag=e(r["recommendation"])
        cards.append(f'<article data-kind="{tag}" data-name="{e(r["name"])}">{img}<div><b>{e(r["name"])}</b><span>{tag} · {r["score"]} 分</span><p>{e(" · ".join(r["reasons"]) or "暂未发现明显质量问题")}</p><small>{e("同组优选 "+r["group"] if "group" in r else "")}</small><label><input type="checkbox"> 标记为保留</label></div></article>')
    body=''.join(cards)
    page='''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>ZV-E10 智能选片</title><style>
body{background:#f0f2ec;color:#16382e;font:15px/1.6 system-ui;max-width:1150px;margin:auto;padding:24px}h1{margin:0}header{margin-bottom:22px}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(245px,1fr));gap:14px}article{background:white;border:1px solid #dbe1d8;border-radius:15px;overflow:hidden}img{width:100%;height:190px;object-fit:contain;background:#1d2d28}article div{padding:12px}b,span,small,label{display:block;overflow-wrap:anywhere}span{color:#27765a}p{font-size:13px;color:#52635b;margin:5px 0}button,select{border-radius:8px;padding:9px;margin:6px 6px 6px 0;background:white;color:#16382e;border:1px solid #cdd9d0;font:inherit}small{color:#697871}label{margin-top:9px}[hidden]{display:none!important}</style>
<header><h1>智能选片</h1><p>技术质量与相似性辅助。创意虚化、剪影和高调照片可能被误判。所有原片保持原样。</p>
<select id="filter"><option>全部</option><option>组内优选</option><option>候选</option><option>复核</option><option>相似待选</option><option>读取失败</option></select><button id="save">导出保留名单</button></header><main>'''+body+'''</main><script>
const cards=[...document.querySelectorAll('article')];document.querySelector('#filter').onchange=e=>cards.forEach(c=>c.hidden=e.target.value!=='全部'&&e.target.value!==c.dataset.kind);
document.querySelector('#save').onclick=()=>{const list=cards.filter(c=>c.querySelector('input').checked).map(c=>c.dataset.name);let url=URL.createObjectURL(new Blob([JSON.stringify(list,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='keepers.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
</script>'''
    with target.open("x",encoding="utf-8") as f:f.write(page)

def main():
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
    files=sorted(f for f in a.folder.iterdir() if f.is_file() and f.suffix.lower() in {".jpg",".jpeg",".png"})
    if not files: p.error("目录没有 JPG/PNG（RAW 请先导出预览或选用 RAW+JPEG）")
    if len(files)>1000:p.error("单次最多 1000 张，请分批")
    rows=analyze(files);report(rows,a.report);print(f"已分析 {len(rows)} 张，报告 {a.report}")
if __name__=="__main__":main()
