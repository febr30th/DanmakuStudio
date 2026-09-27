"""带有明确屏幕定位的任务结果提示。"""

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QShowEvent
from PySide6.QtWidgets import QMessageBox, QWidget


class ResultDialog(QMessageBox):
    def __init__(
        self, parent: QWidget, title: str, text: str, output_directory: Path | None
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setText(text)
        self.setIcon(QMessageBox.Icon.Information)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.addButton("关闭", QMessageBox.ButtonRole.RejectRole)
        if output_directory is not None:
            button = self.addButton("打开输出文件夹", QMessageBox.ButtonRole.ActionRole)
            button.clicked.connect(lambda: self._open_directory(output_directory))

    def _open_directory(self, directory: Path) -> None:
        if not directory.is_dir() or not QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(directory.resolve()))
        ):
            QMessageBox.warning(self.parentWidget(), "无法打开输出文件夹",
                                f"请确认文件夹存在且可以访问：\n{directory}")

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        parent = self.parentWidget()
        if parent is None:
            return
        screen = parent.screen()
        if screen is None:
            return
        available = screen.availableGeometry()
        frame = self.frameGeometry()
        frame.moveCenter(parent.frameGeometry().center())
        # 多显示器允许负坐标；仅限制在父窗口所在屏幕的可用区域内。
        x = max(available.left(), min(frame.left(), available.right() - frame.width() + 1))
        y = max(available.top(), min(frame.top(), available.bottom() - frame.height() + 1))
        self.move(x, y)
