"""Real media regression tests; no downloaded or private fixtures required."""

from dataclasses import replace
import hashlib
import json
import os
import shutil
import subprocess
import sys

import pytest

from danmakustudio.batch import SubtitleMode
from danmakustudio.config.models import DEFAULT_CONFIG
from danmakustudio.core.burner import DanmakuBurner
from danmakustudio.encode.ffmpeg import FFmpegManager
from danmakustudio.errors import EncodeError, TaskCancelled


pytestmark = [pytest.mark.integration, pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
    reason="FFmpeg and ffprobe required",
)]


def run_media(*args):
    return subprocess.run(args, capture_output=True, check=True, timeout=60,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def make_video(path, color="black", duration=2, audio=True):
    args = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
            f"color=c={color}:s=640x360:r=10:d={duration}"]
    if audio:
        args += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={duration}"]
    run_media(*args, "-c:v", "libx264", "-pix_fmt", "yuv420p",
              "-c:a", "aac", "-shortest", str(path))
    return path


def probe(path):
    return json.loads(run_media("ffprobe", "-v", "error", "-show_streams",
                               "-show_format", "-of", "json", str(path)).stdout)


def frame(path, time):
    data = run_media("ffmpeg", "-v", "error", "-ss", str(time), "-i", str(path),
                     "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-").stdout
    assert len(data) == 640 * 360 * 3
    return data


def assert_output(path, duration, audio=True):
    info = probe(path)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"], video["codec_name"]) == (640, 360, "h264")
    assert abs(float(info["format"]["duration"]) - duration) < 0.25
    sounds = [s for s in info["streams"] if s["codec_type"] == "audio"]
    assert bool(sounds) is audio
    if audio:
        assert sounds[0]["codec_name"] == "aac"
    result = run_media("ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-")
    assert not result.stderr
    assert not list(path.parent.glob("*.danmakustudio-*"))


@pytest.fixture
def media(tmp_path):
    folder = tmp_path / "中文 path's space"
    folder.mkdir()
    return make_video(folder / "输入.mp4")


@pytest.mark.parametrize("suffix", ["xml", "lrc"])
def test_real_burn_has_visible_subtitles_at_expected_time(qapp, media, suffix, resource_root):
    subtitle = media.with_suffix("." + suffix)
    content = ('<i><d p="0.5,1,25,16777215,0,0,0,0">Visible [测试表情]</d>'
               '<gift ts="0.7" giftname="测试礼物" giftcount="2" price="10000" user="Test"/></i>'
               if suffix == "xml" else "[00:00.50]Visible subtitle")
    subtitle.write_text(content, encoding="utf-8")
    output = media.with_name("输出.mp4")
    original = hashlib.sha256(media.read_bytes()).digest()
    burner = DanmakuBurner(str(media), str(subtitle), str(output), encode_mode="cpu")
    burner._asset_provider.emoji_dir = resource_root / "assets" / "emoji"
    burner._asset_provider.gift_dir = resource_root / "assets" / "gift"
    burner.run()
    assert_output(output, 2)
    assert max(frame(output, 0.1)) < 20
    assert sum(v > 100 for v in frame(output, 1.5)) > 100
    assert hashlib.sha256(media.read_bytes()).digest() == original
    if suffix == "xml":
        assert "测试表情" in burner._asset_provider.emoji_cache
        assert "测试礼物" in burner._asset_provider.gift_cache


def test_real_multisegment_order_and_subtitle_offset(qapp, media):
    second = make_video(media.with_name("第二段.mp4"), "blue")
    subtitle = media.with_suffix(".lrc")
    subtitle.write_text("[00:00.50]SECOND SEGMENT", encoding="utf-8")
    output = media.with_name("合并.mp4")
    DanmakuBurner([str(media), str(second)], [None, str(subtitle)], str(output),
                  encode_mode="cpu", subtitle_mode=SubtitleMode.PER_SEGMENT).run()
    assert_output(output, 4)
    assert max(frame(output, 1.5)) < 20
    before = frame(output, 2.2)
    after = frame(output, 3.5)
    assert sum(before[2::3]) / (640 * 360) > 200
    assert max(before[0::3]) < 30
    assert sum(v > 100 for v in after[0::3]) > 100


def test_real_cancel_preserves_existing_output_and_allows_retry(qapp, media):
    subtitle = media.with_suffix(".lrc")
    subtitle.write_text("[00:00.00]Cancel me", encoding="utf-8")
    output = media.with_name("取消.mp4")
    output.write_bytes(b"existing output")
    burner = DanmakuBurner(str(media), str(subtitle), str(output), encode_mode="cpu", force=True)
    submit = burner._frame_encoder.submit_frame
    submitted = 0

    def cancel_after_frames(data):
        nonlocal submitted
        submit(data)
        submitted += 1
        if submitted == 3:
            burner.cancel()

    burner._frame_encoder.submit_frame = cancel_after_frames
    with pytest.raises(TaskCancelled):
        burner.run()
    assert submitted == 3
    assert output.read_bytes() == b"existing output"
    assert not list(output.parent.glob("*.danmakustudio-*"))
    DanmakuBurner(str(media), str(subtitle), str(output), encode_mode="cpu", force=True).run()
    assert_output(output, 2)


@pytest.mark.parametrize("suffix", ["mp4", "mkv", "mov", "avi", "flv"])
def test_real_output_containers(qapp, media, suffix):
    subtitle = media.with_suffix(".lrc")
    subtitle.write_text("[00:00.50]Container", encoding="utf-8")
    output = media.with_name("container." + suffix)
    DanmakuBurner(str(media), str(subtitle), str(output), encode_mode="cpu").run()
    assert_output(output, 2)


def test_real_silent_video(qapp, tmp_path):
    video = make_video(tmp_path / "silent.mp4", audio=False)
    subtitle = video.with_suffix(".lrc")
    subtitle.write_text("[00:00.50]Silent", encoding="utf-8")
    output = tmp_path / "output.mp4"
    DanmakuBurner(str(video), str(subtitle), str(output), encode_mode="cpu").run()
    assert_output(output, 2, audio=False)


def cli(*args, path=None):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PYTHONIOENCODING="utf-8")
    if path is not None:
        env["PATH"] = path
    return subprocess.run([sys.executable, "-m", "danmakustudio.cli", *map(str, args)],
                          capture_output=True, timeout=60, env=env)


def test_cli_success_and_failure_exit_codes(media):
    subtitle = media.with_suffix(".lrc")
    subtitle.write_text("[00:00.50]CLI", encoding="utf-8")
    output = media.with_name("cli.mp4")
    result = cli(media, subtitle, "--encode", "cpu", "-o", output)
    assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")
    assert_output(output, 2)
    original = output.read_bytes()
    assert cli(media, subtitle, "--encode", "cpu", "-o", output).returncode == 1
    assert output.read_bytes() == original
    assert cli(media).returncode == 2
    assert cli(media, subtitle, "--encode", "cpu", "-c", media.parent / "missing.yaml").returncode == 1
    assert cli(media, subtitle, "--encode", "cpu", "-o", media, "-f").returncode == 1
    assert cli(media, subtitle, "--encode", "cpu", "-o", media.parent / "missing-tools.mp4", path="").returncode == 1
    corrupt = media.with_name("corrupt.mp4")
    corrupt.write_bytes(b"not a video")
    assert cli(corrupt, subtitle, "--encode", "cpu").returncode == 1
    assert not list(media.parent.glob("*.danmakustudio-*"))


def test_auto_falls_back_to_cpu_when_hardware_unavailable(monkeypatch, media):
    monkeypatch.setattr(FFmpegManager, "_check_nvenc_available", lambda self: False)
    monkeypatch.setattr(FFmpegManager, "_check_qsv_available", lambda self: False)
    assert FFmpegManager(str(media), str(media.with_name("auto.mp4"))).active_pipeline == "cpu"


def test_real_incompatible_segments_fail_before_output(qapp, media):
    second = media.with_name("incompatible.mp4")
    run_media("ffmpeg", "-v", "error", "-i", str(media), "-vf", "scale=320:180", str(second))
    subtitle = media.with_suffix(".lrc")
    subtitle.write_text("[00:00.50]test", encoding="utf-8")
    output = media.with_name("rejected.mp4")
    with pytest.raises(EncodeError, match="不兼容"):
        DanmakuBurner([str(media), str(second)], str(subtitle), str(output), encode_mode="cpu").run()
    assert not output.exists()
    assert not list(media.parent.glob("*.danmakustudio-*"))


@pytest.mark.parametrize("mode,check", [("gpu", "_check_nvenc_available"), ("qsv", "_check_qsv_available")])
def test_real_hardware_pipeline_when_available(qapp, media, mode, check):
    manager = FFmpegManager(str(media), str(media.with_name("probe.mp4")), encode_mode="cpu")
    if not getattr(manager, check)():
        pytest.skip(f"{mode} hardware encoder unavailable on this host")
    subtitle = media.with_suffix(".lrc")
    subtitle.write_text("[00:00.50]Hardware", encoding="utf-8")
    output = media.with_name(mode + ".mp4")
    config = replace(DEFAULT_CONFIG, encode=replace(DEFAULT_CONFIG.encode, cpu_preset="fast"))
    DanmakuBurner(str(media), str(subtitle), str(output), encode_mode=mode, config=config).run()
    assert_output(output, 2)
    assert sum(v > 100 for v in frame(output, 1.5)) > 100
