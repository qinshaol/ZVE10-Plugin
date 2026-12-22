"""Optional PC Remote controller through libgphoto2. Requires a confirmed ZV-E10 (Control).
Only applies requested aperture, shutter, ISO and optional explicit timed capture."""
import argparse, re, shutil, subprocess, time, json
from pathlib import Path

class Remote:
    def __init__(self,exe="gphoto2",run=subprocess.run):
        self.exe=exe;self.run=run
        text=self.call("--auto-detect")
        cameras=[l for l in text.splitlines() if re.search(r"\busb:\d+,\d+",l)]
        if len(cameras)!=1 or not re.search(r"\bSony\s+ZV-E10 \(Control\)\s+usb:",cameras[0]):
            raise ValueError("需要且仅允许一台已识别的第一代 Sony ZV-E10 (Control)")
        self.port=re.search(r"usb:\d+,\d+",cameras[0]).group()
        # Read current config path names; never guess IDs.
        self.keys=self.call("--port",self.port,"--list-config").splitlines()
    def call(self,*args):
        p=self.run([self.exe,*args],check=True,capture_output=True,text=True,timeout=40)
        return p.stdout
    def control(self,*args):return self.call("--port",self.port,*args)
    def config(self,name):
        matches=[p for p in self.keys if p.endswith("/"+name)]
        if len(matches)!=1:raise ValueError(f"相机未提供唯一可识别的 {name} 接口")
        key=matches[0];s=self.control("--get-config",key)
        m=re.search(r"^Current: (.*)$",s,re.M)
        choices=[(int(i),v.strip()) for i,v in re.findall(r"^Choice: (\d+) (.*)$",s,re.M)]
        if not m or not choices or re.search(r"^Readonly: 1$",s,re.M):raise ValueError(f"{name} 不可安全设置")
        return key,m.group(1).strip(),choices
    def plan(self,f,speed,iso):
        plan=[]
        for name,target,normal in [("aperture",f,lambda v:float(v.lower().replace("f/","").replace("f",""))),
             ("shutterspeed","1/"+str(speed),lambda v:v.strip()),
             ("iso",iso,lambda v:v.lower().replace("iso","").strip())]:
            key,current,choices=self.config(name)
            def choose(v):
                try: return normal(v)
                except (ValueError,TypeError):return None
            want=choose(str(target))
            dest=[(i,v) for i,v in choices if want is not None and choose(v)==want]
            old=[(i,v) for i,v in choices if v==current]
            if len(dest)!=1 or len(old)!=1:raise ValueError(f"{name} 目标或原值无法唯一识别 ({target})")
            plan.append((name,key,old[0],dest[0]))
        return plan
    def set_checked(self,name,key,choice):
        i,label=choice
        self.control("--set-config-index",f"{key}={i}")
        if self.config(name)[1]!=label:raise RuntimeError(f"{name} 读回不一致")
    def apply(self,plan):
        changed=[]
        try:
            for name,key,old,new in plan:
                if old==new:continue
                changed.append((name,key,old))
                self.set_checked(name,key,new)
        except Exception as e:
            errors=[]
            for name,key,old in reversed(changed):
                try:self.set_checked(name,key,old)
                except Exception as undo:errors.append(str(undo))
            raise RuntimeError(f"设置失败: {e}; 恢复{'需手动核对: '+str(errors) if errors else '已读回'}") from e
    def capture(self,delay,count,gap,out):
        if not 2<=delay<=30 or not 1<=count<=5 or not 2<=gap<=30:raise ValueError("countdown/interval out of bounds")
        output=Path(out);output.mkdir(parents=True,exist_ok=False)
        for n in range(count):
            for sec in range(delay if n==0 else gap,0,-1):
                print(f"拍摄 {n+1}/{count} · {sec}",flush=True);time.sleep(1)
            print(self.control("--capture-image-and-download","--keep","--filename",str(output/f"couple_{n+1:02d}_%n.%C")),flush=True)

def scenes():
    return json.loads(Path(__file__).with_name("scenes.json").read_text(encoding="utf-8"))
def preset(scene,light):
    s=scenes()[scene-1]
    if light=="flash" and not s["flash_allowed"]:raise ValueError("展馆与飞鸟预设不启用闪光")
    return s["aperture"], 125 if light=="flash" else s["speed"], "100" if light=="flash" else s["iso"]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",type=int,choices=range(1,10),help="1 室内人像 2 窗边逆光 3 餐厅 4 夜景 5 双人 6 扫街 7 美食 8 展馆 9 飞鸟")
    p.add_argument("--light",choices=["natural","flash","led"],default="natural")
    p.add_argument("--aperture",type=float);p.add_argument("--speed",type=int);p.add_argument("--iso")
    p.add_argument("--apply",action="store_true",help="本人已切 M 挡，明确执行拍摄参数设置")
    p.add_argument("--shoot",action="store_true",help="本人明确执行倒计时拍摄")
    p.add_argument("--delay",type=int,default=10);p.add_argument("--count",type=int,default=3);p.add_argument("--gap",type=int,default=4);p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.scene:
        if any(x is not None for x in (a.aperture,a.speed,a.iso)):p.error("不要同时指定场景和单独参数")
        a.aperture,a.speed,a.iso=preset(a.scene,a.light)
    if a.light=="flash" and a.speed and a.speed>160:p.error("iM30 闪光快门不能超过 1/160 秒")
    if a.shoot and (a.out is None or a.out.exists() or not 2<=a.delay<=30 or not 1<=a.count<=5 or not 2<=a.gap<=30):p.error("拍摄需全新输出目录及有效倒计时")
    if a.apply and (a.aperture is None or a.speed is None or a.iso is None):p.error("请提供三个参数")
    if not shutil.which("gphoto2"):p.error("需要 Linux/macOS gphoto2，Windows 用户可先用索尼 Imaging Edge Desktop 或原厂定时自拍")
    r=Remote()
    if any(x is not None for x in (a.aperture,a.speed,a.iso)):
        if any(x is None for x in (a.aperture,a.speed,a.iso)):p.error("请同时提供 aperture/speed/iso")
        if not 1.4<=a.aperture<=16 or not 30<=a.speed<=4000 or str(a.iso).lower() not in {"auto","100","200","400","800","1600","3200","6400","12800"}:p.error("参数超出本助手范围")
        plan=r.plan(a.aperture,a.speed,a.iso)
        for name,_,old,new in plan:print(name,old[1],"→",new[1])
        if a.apply:r.apply(plan)
    if a.shoot:r.capture(a.delay,a.count,a.gap,a.out)
    elif not a.apply:print("只读检查完成；没有修改相机")
if __name__=="__main__":main()
