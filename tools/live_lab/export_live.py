"""Export three-second source clips. Local files only, no camera or Apple Photos access."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from fractions import Fraction


def probe(path):
    data = subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-show_entries", "stream=codec_type,duration,avg_frame_rate,nb_frames",
        "-of", "json", str(path)])
    streams = json.loads(data)["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    if not video or "duration" not in video:
        raise ValueError("没有找到带时长的视频轨道")
    duration = float(video["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("视频时长异常")
    return video, duration, any(s["codec_type"] == "audio" for s in streams)


def read_marks(src, path, duration):
    if path.stat().st_size > 65536:
        raise ValueError("标记文件过大")
    info = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(info, dict) or info.get("clip") != src.stem:
        raise ValueError("标记中的片名与原视频不符")
    lab = info.get("live_lab")
    if not isinstance(lab, dict) or lab.get("version") != 1:
        raise ValueError("没有找到 Live Lab v1 标记")
    length = lab.get("duration_ms")
    if type(length) is not int or abs(length-duration) > 500:
        raise ValueError("标记与视频时长相差超过 0.5 秒，请核对文件")
    return lab.get("marks_ms")


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
                    "-protocol_whitelist", "file", *map(str, args)], check=True)


def export(src, out, marks=None, sidecar=None, offset=0):
    for exe in ("ffmpeg", "ffprobe"):
        if not shutil.which(exe):
            raise ValueError("请先安装 FFmpeg，并将 ffmpeg 和 ffprobe 加入 PATH")
    src = Path(src).resolve(strict=True)
    out = Path(out).absolute()
    if not src.is_file() or src.suffix.lower() not in {".mp4", ".mov"}:
        raise ValueError("请使用本地 MP4 或 MOV 文件")
    if out.exists() or out.is_symlink():
        raise ValueError("输出目录已存在，请换一个新目录")
    video, duration, audio = probe(src)
    length = round(duration*1000)
    if sidecar is not None:
        marks = read_marks(src, Path(sidecar), length)
    if (not isinstance(marks, list) or not 1 <= len(marks) <= 32
            or any(type(m) is not int for m in marks) or marks != sorted(set(marks))):
        raise ValueError("需要 1 到 32 个按时间递增且不重复的毫秒标记")
    adjusted = [m+offset for m in marks]
    if any(m < 1500 or m+1500 > length for m in adjusted):
        raise ValueError("至少有一个标记前后不足 1.5 秒，请调整时间")
    rate = float(Fraction(video["avg_frame_rate"]))
    if not 1 <= rate <= 130:
        raise ValueError("帧率不支持")
    fps = min((24, 25, 30, 50, 60, 100, 120), key=lambda f: abs(f-rate))
    out.mkdir(parents=True)
    try:
        for i, m in enumerate(adjusted, 1):
            folder = out / f"{i:02d}_{m}ms"
            folder.mkdir()
            clip = folder / "motion.mp4"
            cover = folder / "cover.jpg"
            ffmpeg("-ss", f"{(m-1500)/1000:.3f}", "-i", src,
                   "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1",
                   "-vf", f"fps={fps}:start_time=0:round=near", "-t", "3",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                   "-c:a", "aac", "-movflags", "+faststart", clip)
            stream, seconds, has_audio = probe(clip)
            frames = int(stream.get("nb_frames", 0))
            if frames != fps*3 or abs(seconds-3) > 0.002 or audio != has_audio:
                raise ValueError("输出帧数、时长或音轨检查失败")
            ffmpeg("-ss", f"{m/1000:.3f}", "-i", src, "-map", "0:v:0",
                   "-frames:v", "1", "-q:v", "2", "-map_metadata", "-1", cover)
            if cover.stat().st_size < 100:
                raise ValueError("无法生成封面")
            manifest = dict(source=src.name, mark_ms=m, offset_ms=offset,
                            start_ms=m-1500, end_ms=m+1500, frames=frames,
                            seconds=seconds, fps=fps, audio=audio, apple_live_photo=False)
            (folder/"manifest.json").write_text(json.dumps(manifest, ensure_ascii=False,
                                                        indent=2), encoding="utf-8")
    except BaseException:
        shutil.rmtree(out)
        raise
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--mark-ms", action="append", type=int)
    g.add_argument("--sidecar", type=Path)
    p.add_argument("--offset-ms", type=int, default=0)
    p.add_argument("--output-dir", type=Path, required=True)
    a = p.parse_args()
    try:
        print(export(a.video, a.output_dir, a.mark_ms, a.sidecar, a.offset_ms))
    except (ValueError, OSError, subprocess.CalledProcessError, ZeroDivisionError) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
