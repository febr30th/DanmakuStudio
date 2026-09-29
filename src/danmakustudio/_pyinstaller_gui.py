"""PyInstaller GUI entry point."""

from __future__ import annotations

import sys


def smoke_test(report_path: str, video: str | None = None,
               subtitle: str | None = None, output: str | None = None) -> int:
    """Exercise frozen imports and native Qt initialization without user interaction."""
    import traceback
    from pathlib import Path

    try:
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication

        from danmakustudio.gui import DanmakuStudioWindow, apply_theme

        app = QApplication([sys.argv[0]])
        apply_theme(app)
        window = DanmakuStudioWindow()
        window.create()
        window.ensurePolished()
        if video is not None:
            from danmakustudio.core.burner import DanmakuBurner

            if subtitle is None or output is None:
                raise ValueError("Encoding smoke test requires video, subtitle and output")
            DanmakuBurner(video, subtitle, output, encode_mode="cpu").run()
        QTimer.singleShot(100, app.quit)
        result = app.exec()
        window.close()
        if result != 0:
            raise RuntimeError(f"Qt event loop returned {result}")
        Path(report_path).write_text("OK\n", encoding="utf-8")
        return 0
    except Exception:
        Path(report_path).write_text(traceback.format_exc(), encoding="utf-8")
        return 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-test":
        raise SystemExit(smoke_test(sys.argv[2]))
    if len(sys.argv) == 6 and sys.argv[1] == "--encode-smoke-test":
        raise SystemExit(smoke_test(*sys.argv[2:]))
    from danmakustudio.gui import main

    main()
