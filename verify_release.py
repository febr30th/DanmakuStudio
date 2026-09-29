"""Verify an extracted candidate EXE using synthetic media and Python stdlib.

FFmpeg/ffprobe must be on PATH. Output directory must not already exist.
"""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
from time import perf_counter


def run(*args, timeout=120):
    return subprocess.run(list(map(str, args)), capture_output=True, check=True,
                          timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def verify(exe, directory, duration):
    directory.mkdir(parents=True, exist_ok=False)
    video = directory / "测试 input.mp4"
    run("ffmpeg", "-v", "error", "-f", "lavfi", "-i",
        f"color=c=black:s=640x360:r=10:d={duration}",
        "-f", "lavfi", "-i", f"sine=frequency=440:duration={duration}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", video)
    original = hashlib.sha256(video.read_bytes()).hexdigest()
    report = {"exe": str(exe), "exe_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
              "platform": platform.platform(), "python": platform.python_version(),
              "ffmpeg": run("ffmpeg", "-version").stdout.decode().splitlines()[0],
              "duration_seconds": duration, "resolution": "640x360", "fps": 10, "runs": []}
    for kind in ("xml", "lrc"):
        subtitle = directory / ("测试 subtitle." + kind)
        times = range(2, duration)
        if kind == "xml":
            content = "<i>" + "".join(
                f'<d p="{t},1,25,16777215,0,0,0,0">Frame test {t} 中文</d>' for t in times
            ) + '</i>'
        else:
            content = "\n".join(f"[{t // 60:02}:{t % 60:02}.00]Frame test {t} 中文" for t in times)
        subtitle.write_text(content, encoding="utf-8")
        output = directory / f"成品 {kind}.mp4"
        startup = directory / f"{kind}-smoke.txt"
        started = perf_counter()
        result = subprocess.run(
            [str(exe), "--encode-smoke-test", str(startup), str(video), str(subtitle), str(output)],
            cwd=directory, capture_output=True, timeout=max(120, duration * 2),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        elapsed = perf_counter() - started
        assert result.returncode == 0, result.stderr.decode(errors="replace")
        assert startup.read_text(encoding="utf-8").strip() == "OK"
        info = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format",
                              "-of", "json", output).stdout)
        video_info = next(s for s in info["streams"] if s["codec_type"] == "video")
        audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
        assert (video_info["width"], video_info["height"], video_info["codec_name"]) == (640, 360, "h264")
        assert audio["codec_name"] == "aac"
        assert abs(float(info["format"]["duration"]) - duration) < 0.25
        decoded = run("ffmpeg", "-v", "error", "-xerror", "-i", output, "-f", "null", "-",
                      timeout=max(120, duration))
        assert not decoded.stderr, decoded.stderr.decode(errors="replace")
        for timestamp, visible in ((1, False), (4, True), (duration - 1, True)):
            data = run("ffmpeg", "-v", "error", "-ss", timestamp, "-i", output,
                       "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-").stdout
            assert len(data) == 640 * 360 * 3
            assert (sum(v > 100 for v in data) > 100) == visible, (kind, timestamp)
        run("ffmpeg", "-v", "error", "-ss", 4, "-i", output, "-frames:v", "1",
            directory / f"preview-{kind}.png")
        assert hashlib.sha256(video.read_bytes()).hexdigest() == original
        assert not list(directory.glob("*.danmakustudio-*"))
        report["runs"].append({"format": kind, "elapsed_seconds": round(elapsed, 2),
                               "output_bytes": output.stat().st_size,
                               "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                               "status": "passed"})
    (directory / "verification.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--duration", default=10, type=int)
    args = parser.parse_args()
    if args.duration < 6:
        parser.error("duration must be at least 6 seconds")
    verify(args.exe.resolve(), args.output.resolve(), args.duration)
