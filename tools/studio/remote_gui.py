"""Optional computer-side one-click scene and timer GUI. No connected camera access on launch."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading, queue
from pathlib import Path
from remote import Remote, scenes, preset
from datetime import datetime
import shutil

def app():
    root=tk.Tk();root.title("ZV-E10 拍摄工作室 · 电脑遥控");root.geometry("540x510")
    box=ttk.Frame(root,padding=20);box.pack(fill='both',expand=True)
    ttk.Label(box,text="一键场景设置",font=("TkDefaultFont",18,"bold")).pack(anchor="w")
    ttk.Label(box,text="初代 ZV-E10 · USB PC Remote · gPhoto2").pack(anchor="w")
    ttk.Label(box,text="先在机身设 M 挡，关闭原厂遥控软件。\n闪光时关闭静音拍摄，并手动调灯。",wraplength=480).pack(anchor="w",pady=12)
    data=scenes()
    combo=ttk.Combobox(box,values=[s["name"] for s in data],state="readonly");combo.current(0);combo.pack(fill="x")
    modes=ttk.Combobox(box,values=["自然光","iM30 直闪","C10 常亮"],state="readonly");modes.current(0);modes.pack(fill="x",pady=8)
    lbl=ttk.Label(box,wraplength=480);lbl.pack(anchor="w",pady=8)
    buttons=[];q=queue.Queue();busy=False
    def values():return preset(combo.current()+1,["natural","flash","led"][modes.current()])
    def refresh(*_):
        try:f,s,i=values();lbl.config(text=f"M 挡   F{f:g}  ·  1/{s} 秒  ·  ISO {i.upper()}")
        except ValueError as e:lbl.config(text=str(e))
    combo.bind("<<ComboboxSelected>>",refresh);modes.bind("<<ComboboxSelected>>",refresh);refresh()
    log=tk.Text(box,height=6,wrap="word");log.pack(side="bottom",fill="both",expand=True,pady=8)
    def work(fn):
        nonlocal busy
        if busy:return
        if not shutil.which("gphoto2"):
            messagebox.showerror("缺少依赖","需要安装并可调用 gPhoto2。Windows 可使用索尼 Imaging Edge Desktop 手动设置。");return
        busy=True
        for b in buttons:b.config(state="disabled")
        log.insert("end","正在执行；请勿拔掉 USB。\n")
        def task():
            try:q.put(fn())
            except Exception as e:q.put("失败："+str(e))
        threading.Thread(target=task,daemon=True).start()
    def poll():
        nonlocal busy
        try:
            msg=q.get_nowait();log.insert("end",str(msg)+"\n");log.see("end");busy=False
            for b in buttons:b.config(state="normal")
        except queue.Empty:pass
        root.after(100,poll)
    def apply():
        try:f,s,i=values()
        except ValueError as e:messagebox.showerror("场景提示",str(e));return
        def fn():
            r=Remote();plan=r.plan(f,s,i);r.apply(plan)
            return "已读回确认： "+", ".join(f"{name}={new[1]}" for name,_,_,new in plan)
        work(fn)
    def couple():
        d=filedialog.askdirectory(title="选择保存照片的父目录")
        if not d:return
        out=Path(d)/("couple_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
        if not messagebox.askyesno("开始拍摄","10 秒后拍第一张，之后每隔 4 秒拍一张，共 3 张。请确认相机已对焦和取景。"):return
        work(lambda:(Remote().capture(10,3,4,out),f"照片输出目录 {out}")[1])
    for title,fn in (("一键应用场景",apply),("情侣定时自拍",couple)):
        b=ttk.Button(box,text=title,command=fn);b.pack(fill="x",pady=4);buttons.append(b)
    def close():
        if busy:messagebox.showwarning("正在操作","请等待当前相机操作完成。")
        else:root.destroy()
    root.protocol("WM_DELETE_WINDOW",close);root.after(100,poll);root.mainloop()
if __name__=="__main__":app()
