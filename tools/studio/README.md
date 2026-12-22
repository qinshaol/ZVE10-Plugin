# ZV-E10 Photo Studio · v0.3.0 开发版

首先感谢 [nolan2628](https://github.com/nolan2628/ZVE10-Plugin) 开源原插件，也感谢所有贡献者。我们保留原项目 GPLv3 许可证、原始功能和致谢；特别感谢 LiveCanvas 与其上游作者提供的 Apple 配对资源技术。详细署名和许可证见 [CREDITS.md](CREDITS.md)。

本分支集成三个阶段，代码已做主机测试。**没有构建可安装的 ARM 插件，也没有验证真机与 iPhone 导入。请勿把源码复制到相机运行。**

## 目前可以在哪里使用

| 功能 | 已实现 | 验证范围及限制 |
|---|---|---|
| 一键场景设置 | 9 个场景，机内选取建议；电脑端可调用 gPhoto2 应用光圈、快门、ISO，支持图形界面 | 机内读写曝光参数未接入；电脑遥控通过模拟设备测试 |
| 曝光指导 | 试拍反馈、相对 EV、快门同步警告 | 不读取照片测光值，曝光以实拍为准 |
| iM30 闪光 | GN 15 估算、7 档功率和范围提醒 | 拨盘手动设定，无 TTL 自动控制或 HSS |
| C10 常亮 | 亮度、色温、灯位及试拍建议 | 经验估算，未校准实际光照；灯具手动设定 |
| Live 照片 | 录像标记、三秒导出、JPG/MOV 配对元数据 | 25/30/50 fps 的含声及无声文件检查通过；相机标记及 PhotoKit 未验证 |
| 情侣自拍 | 5 个姿势、机内双人构图线、网页练习倒计时、可选电脑定时拍摄 | 网页提示不触发相机；gPhoto2 实际拍摄待测，可直接用原厂定时连拍 |
| 构图参考 | 增加居中、双人、黄金分割，沿用原项目实时画幅遮罩 | 构图坐标逻辑测试通过；面板渲染、字库待测试 |
| 无线传输 | 原插件 HTTP 相册下载、列表分页、Range 续传、重复文件检查 | 模拟 HTTP 测试；不更改相机、路由器和原插件网络设置，真机吞吐未测 |
| 智能选片 | 技术质量评分、相似组、组内推荐、人工勾选导出名单 | JPG/PNG，算法启发式，未识别表情、眼睛和语义 |
| 废片检测 | 模糊、过暗、过亮、相似及读取错误 | 有误判可能，全部原图保持只读 |
| 预拍缓存 | 电脑接入视频源后持续维护前后帧的滚动缓存 | 24/30/60 fps，受内存上限约束；不控制相机内部预拍，无音频；合成帧测试 |

## 快速开始

浏览器直接打开 [Studio.html](Studio.html) 进行构图和自拍演练。[拍摄助手](../coach/ZVE10-Guide.html) 包含场景、闪光和补光建议。两网页均可离线运行。本地照片不上传。UI 暂未在实际显示设备验收。

其余电脑工具使用 Python 3.11+、Pillow、NumPy；视频需要 FFmpeg/FFprobe 在 PATH 中。建议在项目根目录使用 Python 虚拟环境，安装 `python -m pip install -r tools/studio/requirements.txt`。所有命令从仓库根目录运行，输出目录使用新目录以保留原片。

### 一键设置与情侣自拍

第一代 ZV-E10 原厂电脑遥控入口见 [Sony Help Guide](https://helpguide.sony.net/ilc/2070/v1/zh-cn/contents/TP0002431896.html)。[gPhoto 支持列表](https://gphoto.sourceforge.io/proj/libgphoto2/support.php) 列出 ZV-E10 (Control)；实际不同固件、驱动和设置可能不同。Linux/macOS 在支持的 gPhoto2 环境下可运行：

    python tools/studio/remote_gui.py
    python tools/studio/remote.py --scene 1
    python tools/studio/remote.py --scene 5 --light natural --apply
    python tools/studio/remote.py --shoot --delay 10 --count 3 --gap 4 --out couple

首先机身设 M 挡，开启 PC Remote，连接 USB，关闭可能占用相机的其他遥控程序。仅当确实识别出一台初代 Control 相机时才允许写入。设置前读出配置选项与旧值，使用准确的选项序号，逐项读回；失败尝试恢复原值。恢复也可能失败，界面会提示人工核对。注意取景、对焦和灯光需自己确认；不自动切换曝光模式。iM30 选场景闪光时固定 ISO 100 和 1/125 秒。只有点击应用、显式 --apply 才写参数；只有显式 --shoot 或点击自拍才触发拍照。Windows 用户可使用原厂 Imaging Edge Desktop 或原厂自拍模式；本工具暂未提供 Windows 原生遥控后端。gPhoto2 [已知问题](https://github.com/gphoto/libgphoto2/issues/1165) 也意味着必须检查每次实际读回。

机内原厂自拍入口为「拍摄模式 → 自拍定时（连拍）」，例如 10 秒 3 张。[原厂说明](https://helpguide.sony.net/ilc/2070/v1/zh-cn/contents/TP0001118425.html)。网页倒计时仅供练习；机内新构图线在原插件的画幅辅助线切换入口使用。

### Apple 实况资源

    python tools/studio/pair.py C0001.MP4 --mark-ms 4000 --output-dir live

也支持 `--sidecar C0001.JSN` 和 `--offset-ms`。导出每个标记的三秒素材，再用精确中间帧生成独立 JPG，和 MOV 共享 UUID，附 still-image-time 数据轨。视频和音频帧数/时长、配对标识和封面时刻经文件级检查。将 Apple 子目录下同名 JPG/MOV 交给能按配对资源导入的工具，普通文件传输不保证保留 Live 关联。PhotoKit 未测。封面是视频帧，非 24MP RAW。不要对已经配对的视频进行普通重编码。

### 无线导入及质量检查

先在原插件开启 HTTP 共享，在相机上读取同局域网其 IP 与端口，打开相册刷新列表。停止拍摄后再传输：

    python tools/studio/transfer.py http://相机IP:端口 --type jpg --out photos
    python tools/studio/transfer.py http://相机IP:端口 --type jpg --out photos --all
    python tools/studio/select_photos.py photos --report review.html

也可分别选择 arw/mp4；使用 --name DSC0001.JPG 选择具体文件。仅连接用户指定的局域网 IPv4。目标文件带路径哈希，避免跨文件夹重名。续传保留 .part，并比较相机返回的 ETag、长度、文件头尾样本和已有部分边界；相机现有 ETag 由路径和长度生成，远端无全文件哈希，样本不能防止所有等长内容变化。不要在同一输出目录并发启动下载或在相机上替换原片。如果已有本地成片内容冲突，保留它并报错。筛选器按缩略图灰度 Laplacian、暗部和亮部像素比例及差异哈希评分，允许主观复核；不能识别所有对焦失败、闭眼等情况，不会删除任何照片。

### 预拍缓存（电脑输入）

    python tools/studio/prebuffer.py sample.mp4 --out pre
    python tools/studio/prebuffer.py "设备名称" --device --out pre

实时输入使用 FFmpeg 的 DirectShow（Windows）或 v4l2（Linux，传入 /dev/videoN）。只有已连接的 UVC/采集卡等标准视频源才可用；机身直连方式、分辨率和帧率由驱动决定，未验证具体相机 UVC 兼容性。默认 640×360 30 fps 无声，初始 1.5 秒缓冲填满后回车截取随后的 1.5 秒，并编码 MP4。q 回车停止。单次只允许一个片段，编码时可能短暂停止读入。缓存预算 256 MiB，拒绝过高分辨率组合。机内原生拍照前缓存尚需已验证的编码接口、内存、热量和功耗测试。

## 复测

    bash tools/coach/check.sh
    bash tools/live_lab/tests/check.sh
    python tools/studio/test_pair.py
    python tools/studio/test_studio.py
    cc -std=c11 -Wall -Wextra -Werror -Itools/studio/stubs -Iinclude src/zvp_aspect.c tools/studio/test_aspect.c -o test-aspect
    ./test-aspect

上游主线基线 c45a18773108819836d9494c8ced6bd5c639a715。真机集成前必须遵循原项目 AGENTS.md 与安装技能，重新生成字库、ARM ABI 检查，先使用专用测试机。ZVP_COACH 和 ZVP_LIVE_LAB 两个实验编译选项默认关闭；原有构图默认值保留，构图线循环扩展为六项。所有新增机内功能未验证硬件兼容性。

**仅在 feature/photo-studio 开发，main 和作者仓库不作修改。**
