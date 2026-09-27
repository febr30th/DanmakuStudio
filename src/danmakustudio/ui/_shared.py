"""GUI 组件共享的轻量辅助函数。"""

from __future__ import annotations

import os
import sys
import json
from dataclasses import dataclass
from pathlib import Path


def get_app_dir() -> Path:
    """返回程序目录，兼容源码运行和 PyInstaller。"""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def last_dir_path() -> Path:
    return Path.home() / ".danmakustudio_last_dir.txt"


def last_config_dir_path() -> Path:
    return Path.home() / ".danmakustudio_last_config_dir.txt"


def output_location_path() -> Path:
    return Path.home() / ".danmakustudio_output_location.json"


@dataclass
class OutputLocation:
    """分别记住实际输出目录与是否跟随第一段视频目录。"""

    last_directory: str = ""
    follow_input: bool = True

    @classmethod
    def load(cls) -> OutputLocation:
        try:
            data = json.loads(output_location_path().read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("directory"), str):
                return cls(data["directory"], data.get("follow_input") is not False)
        except (OSError, ValueError):
            pass
        return cls()

    def remember(self, directory: Path, input_directory: Path | None) -> None:
        self.last_directory = str(directory.resolve())
        self.follow_input = (
            input_directory is not None
            and directory.resolve() == input_directory.resolve()
        )
        try:
            output_location_path().write_text(
                json.dumps({"directory": self.last_directory,
                            "follow_input": self.follow_input}, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:
            pass

    def directory(self, input_directory: Path | None, fallback: Path) -> Path:
        if self.follow_input and input_directory is not None and input_directory.is_dir():
            return input_directory
        if self.last_directory and Path(self.last_directory).is_dir():
            return Path(self.last_directory)
        if input_directory is not None and input_directory.is_dir():
            return input_directory
        return fallback if fallback.is_dir() else get_app_dir()


def source_project_dir() -> Path:
    """返回源码项目目录；打包后不可用时回退到当前目录。"""
    candidate = Path(__file__).resolve().parents[3]
    if (candidate / "pyproject.toml").is_file():
        return candidate
    return Path.cwd()


def dialog_start_dir_from_path(path_text: str, fallback: str) -> str:
    """根据输入框路径推导文件对话框的起始目录。"""
    raw_path = os.path.expandvars(os.path.expanduser(path_text.strip()))
    if raw_path:
        path = Path(raw_path)
        if path.is_file():
            return str(path.parent)
        if path.is_dir():
            return str(path)
        if path.parent.is_dir():
            return str(path.parent)

    if fallback and os.path.isdir(fallback):
        return fallback

    return str(get_app_dir())


def config_dialog_start_location(path_text: str, last_config_dir: str = "") -> str:
    """按配置文件场景的优先级返回打开对话框的初始位置。"""
    raw_path = os.path.expandvars(os.path.expanduser(path_text.strip()))
    if raw_path:
        selected_path = Path(raw_path)
        if selected_path.is_file():
            # 传入完整文件名，让 QFileDialog 打开后直接高亮当前选择。
            return str(selected_path)
        if selected_path.is_dir():
            return str(selected_path)
        if selected_path.parent.is_dir():
            return str(selected_path)

    default_dirs = (
        Path(last_config_dir) if last_config_dir else None,
        get_app_dir(),
        source_project_dir(),
        Path(sys.executable).resolve().parent,
        Path.home(),
    )
    for candidate in default_dirs:
        if candidate is not None and candidate.is_dir():
            return str(candidate)

    return str(Path.cwd())


def format_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    minutes, sec = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{sec:02d}"
    return f"{minutes:02d}:{sec:02d}"
