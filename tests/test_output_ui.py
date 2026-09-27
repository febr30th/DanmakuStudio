"""输出目录偏好与最小化后的结果提示回归测试。"""

from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QFileDialog

from danmakustudio.batch import BatchJob
from danmakustudio.ui import _shared
from danmakustudio.ui._shared import OutputLocation
from danmakustudio.ui.main_window import DanmakuStudioWindow
from danmakustudio.ui.result_dialog import ResultDialog
from danmakustudio.ui.task_editor import TaskDetailDialog


@pytest.fixture(autouse=True)
def isolated_preferences(tmp_path, monkeypatch):
    monkeypatch.setattr(_shared, "output_location_path", lambda: tmp_path / "output.json")


def test_output_preference_follows_new_input_and_remembers_fallback(tmp_path):
    old_input = tmp_path / "old"
    new_input = tmp_path / "new"
    old_input.mkdir()
    new_input.mkdir()
    preference = OutputLocation()
    preference.remember(old_input, old_input)

    restored = OutputLocation.load()
    assert restored.follow_input
    assert restored.directory(new_input, tmp_path) == new_input
    assert restored.directory(None, tmp_path) == old_input


def test_fixed_output_and_missing_directory_fallback(tmp_path):
    output = tmp_path / "output"
    source = tmp_path / "source"
    output.mkdir()
    source.mkdir()
    preference = OutputLocation()
    preference.remember(output, source)

    restored = OutputLocation.load()
    assert not restored.follow_input
    assert restored.directory(source, tmp_path) == output
    output.rmdir()
    assert restored.directory(source, tmp_path) == source
    assert restored.directory(None, tmp_path) == tmp_path


def test_corrupt_preferences_use_default(tmp_path):
    (tmp_path / "output.json").write_text("broken", encoding="utf-8")
    assert OutputLocation.load() == OutputLocation()


def test_choose_directory_preserves_filename_and_cancel_keeps_directory(qapp, tmp_path, monkeypatch):
    output = tmp_path / "output"
    output.mkdir()
    dialog = TaskDetailDialog(replace(
        BatchJob.single(tmp_path / "video.mp4", tmp_path / "video.xml"),
        output_path=tmp_path / "自定义.mkv",
    ))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: str(output))
    dialog.choose_output()
    assert dialog.output_name_edit.text() == "自定义.mkv"
    assert dialog.output_directory_edit.text() == str(output)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: "")
    dialog.choose_output()
    assert dialog.output_directory_edit.text() == str(output)
    dialog.close()


@pytest.mark.parametrize("fixed", [False, True])
def test_editor_generates_name_in_preferred_directory(qapp, tmp_path, monkeypatch, fixed):
    source = tmp_path / "source"
    output = tmp_path / "output"
    source.mkdir()
    output.mkdir()
    video = source / "part1.mp4"
    video.touch()
    dialog = TaskDetailDialog(
        BatchJob.empty(output), output_directory=output if fixed else None,
        start_dir=source,
    )
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *_: ([str(video)], ""))
    dialog.add_videos()
    expected_directory = output if fixed else source
    assert dialog.output_name_edit.text() == "part1-弹幕版.mp4"
    assert Path(dialog.output_directory_edit.text()) == expected_directory
    dialog.output_name_edit.setText("custom.mkv")
    dialog._mark_output_customized()
    dialog._update_default_output()
    assert dialog.output_name_edit.text() == "custom.mkv"
    dialog.close()


@pytest.mark.parametrize("follow_input", [False, True])
def test_confirmed_directory_is_restored_for_new_task(qapp, tmp_path, monkeypatch, follow_input):
    output = tmp_path / "output"
    source = tmp_path / "source"
    output.mkdir()
    source.mkdir()
    video = source / "first.mp4"
    subtitle = source / "first.xml"
    video.touch()
    subtitle.touch()
    target = source if follow_input else output
    window = DanmakuStudioWindow()
    monkeypatch.setattr(window, "_save_last_dir", lambda *_: None)

    def confirm_editor(dialog):
        dialog._video_paths = [video]
        dialog._subtitle_paths = [subtitle]
        dialog.output_name_edit.setText("自定义.mkv")
        dialog.output_directory_edit.setText(str(target))
        dialog.accept_task()
        return dialog.result()

    monkeypatch.setattr(TaskDetailDialog, "exec", confirm_editor)
    window.choose_items()
    assert window.pending_job.output_path == target / "自定义.mkv"
    assert OutputLocation.load().follow_input == follow_input
    window.close()

    next_video = tmp_path / "second.mp4"
    next_video.touch()
    restored = DanmakuStudioWindow()
    captured = []

    def inspect_editor(dialog):
        assert Path(dialog.output_directory_edit.text()) == target
        dialog._video_paths = [next_video]
        dialog._update_default_output()
        captured.append((dialog.output_name_edit.text(), Path(dialog.output_directory_edit.text())))
        return 0

    monkeypatch.setattr(TaskDetailDialog, "exec", inspect_editor)
    restored.choose_items()
    assert captured == [("second-弹幕版.mp4", tmp_path if follow_input else output)]
    restored.close()


def test_selecting_directory_does_not_stop_generated_names(qapp, tmp_path, monkeypatch):
    output = tmp_path / "output"
    output.mkdir()
    dialog = TaskDetailDialog(BatchJob.empty(tmp_path))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: str(output))
    dialog.choose_output()
    dialog._video_paths = [tmp_path / "one.mp4", tmp_path / "two.mp4"]
    dialog._update_default_output()
    assert dialog.output_name_edit.text() == "one-合并弹幕版.mp4"
    assert Path(dialog.output_directory_edit.text()) == output
    dialog._video_paths.reverse()
    dialog._update_default_output()
    assert dialog.output_name_edit.text() == "two-合并弹幕版.mp4"
    dialog.close()


@pytest.mark.parametrize("name", ["../escape.mp4", "C:\\escape.mp4", "", "bad?.mp4"])
def test_output_name_cannot_override_directory(qapp, tmp_path, monkeypatch, name):
    from PySide6.QtWidgets import QMessageBox
    dialog = TaskDetailDialog(BatchJob.single(tmp_path / "video.mp4", tmp_path / "video.xml"))
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *_: warnings.append(True))
    dialog.output_name_edit.setText(name)
    dialog.accept_task()
    assert warnings
    assert dialog.result() == 0
    dialog.close()


@pytest.mark.parametrize("generated,skipped,failed,cancelled,can_open", [
    (1, 0, 0, False, True), (0, 1, 0, False, True),
    (0, 0, 1, False, False), (0, 0, 0, True, False),
])
def test_summary_while_minimized_shows_once_after_restore(
    qapp, tmp_path, generated, skipped, failed, cancelled, can_open,
):
    window = DanmakuStudioWindow()
    window.pending_job = BatchJob.single(tmp_path / "video.mp4", tmp_path / "video.xml")
    window.showMinimized()
    qapp.processEvents()
    window.on_worker_summary(1, generated, skipped, failed, cancelled)
    assert window._result_dialog is None
    assert window._pending_result is not None

    window.showNormal()
    qapp.processEvents()
    qapp.processEvents()
    dialog = window._result_dialog
    assert dialog is not None and dialog.isVisible()
    assert window._pending_result is None
    assert any(b.text() == "打开输出文件夹" for b in dialog.buttons()) == can_open
    assert window.pending_job is not None if cancelled else window.pending_job is None
    assert window.screen().availableGeometry().contains(dialog.frameGeometry())
    center_distance = dialog.frameGeometry().center() - window.frameGeometry().center()
    assert abs(center_distance.x()) <= 2 and abs(center_distance.y()) <= 2
    dialog.reject()
    qapp.processEvents()
    window.showMinimized()
    window.showNormal()
    qapp.processEvents()
    assert window._result_dialog is None
    window.close()


def test_result_open_uses_completed_directory_and_local_url(qapp, tmp_path, monkeypatch):
    from danmakustudio.ui.result_dialog import QDesktopServices

    completed = tmp_path / "成品 output"
    completed.mkdir()
    window = DanmakuStudioWindow()
    window.pending_job = BatchJob.single(completed / "video.mp4", completed / "video.xml")
    window.on_worker_summary(1, 1, 0, 0)
    window.output_location.remember(tmp_path, None)
    window.show()
    qapp.processEvents()
    qapp.processEvents()
    urls = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: urls.append(url) or True)
    dialog = window._result_dialog
    assert dialog is not None
    next(b for b in dialog.buttons() if b.text() == "打开输出文件夹").click()
    assert len(urls) == 1 and urls[0].isLocalFile()
    assert Path(urls[0].toLocalFile()) == completed
    window.close()


def test_dialog_clamps_to_screen_edge(qapp):
    window = DanmakuStudioWindow()
    available = window.screen().availableGeometry()
    window.setGeometry(QRect(available.right() - 50, available.bottom() - 50, 880, 680))
    window.show()
    dialog = ResultDialog(window, "处理结果", "处理完成", None)
    dialog.open()
    qapp.processEvents()
    assert window.screen().availableGeometry().contains(dialog.frameGeometry())
    dialog.reject()
    window.close()
