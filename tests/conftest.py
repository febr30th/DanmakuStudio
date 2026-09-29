"""全局 pytest fixture

集中管理 Qt 应用、字体、图片缓存等共享 fixture，避免各测试文件重复定义。
"""

import os
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage
from PySide6.QtWidgets import QApplication

from danmakustudio.config import DEFAULT_CONFIG
from danmakustudio.input.parser import parse_xml
from danmakustudio.render.assets import load_image_assets
from danmakustudio.utils import extract_emoji_names

style = DEFAULT_CONFIG.style

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

LINE_HEIGHT = 36
FONT_SIZE = style.font_size


@dataclass
class MockAssetLoader:
    """模拟 AssetLoader，提供测试所需的字体、缓存和度量信息。"""

    font: QFont
    fm: QFontMetrics
    line_height: int
    emoji_cache: dict
    gift_cache: dict
    bg_color: QColor


@pytest.fixture
def asset_loader(font, font_metrics, emoji_cache, gift_cache):
    return MockAssetLoader(
        font=font,
        fm=font_metrics,
        line_height=LINE_HEIGHT,
        emoji_cache=emoji_cache,
        gift_cache=gift_cache,
        bg_color=QColor(20, 20, 20, 150),
    )


def pytest_addoption(parser):
    parser.addoption(
        "--xml-path",
        default=os.getenv("DANMAKU_XML"),
        help="外部 XML 弹幕文件路径（默认使用自动生成的测试素材）",
    )


# =============================================================================
# Qt & 字体
# =============================================================================


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv)
    yield app


@pytest.fixture(scope="session")
def font(qapp):
    f = QFont("Microsoft YaHei", FONT_SIZE)
    f.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return f


@pytest.fixture(scope="session")
def font_metrics(font):
    return QFontMetrics(font)


# =============================================================================
# 图片缓存
# =============================================================================


@pytest.fixture(scope="session")
def emoji_cache(qapp, resource_root):
    cache: dict[str, QImage] = {}
    directory = resource_root / "assets" / "emoji"
    if directory.exists():
        names = {p.stem for p in directory.glob("*.png")}
        load_image_assets(directory, names, LINE_HEIGHT, cache, "emoji")
    return cache


@pytest.fixture(scope="session")
def gift_cache(qapp, resource_root):
    cache: dict[str, QImage] = {}
    directory = resource_root / "assets" / "gift"
    if directory.exists():
        names = {p.stem for p in directory.glob("*.png")}
        load_image_assets(directory, names, LINE_HEIGHT, cache, "gift")
    return cache


# =============================================================================
# XML 解析结果（仅当文件存在时可用）
# =============================================================================


@pytest.fixture(scope="session")
def resource_root(request, tmp_path_factory, qapp):
    if request.config.getoption("--xml-path"):
        return _PROJECT_ROOT
    root = tmp_path_factory.mktemp("synthetic-assets")
    for kind, name, color in (("emoji", "测试表情", "yellow"), ("gift", "测试礼物", "red")):
        directory = root / "assets" / kind
        directory.mkdir(parents=True)
        picture = QImage(32, 24, QImage.Format.Format_ARGB32)
        picture.fill(QColor(color))
        assert picture.save(str(directory / f"{name}.png"))
    (root / "test.xml").write_text(
        '<i><d p="0.5,1,25,16777215,0,0,0,0">你好[测试表情]</d>'
        '<gift ts="1.0" giftname="测试礼物" giftcount="2" price="100" user="测试用户"/></i>',
        encoding="utf-8",
    )
    return root


@pytest.fixture(scope="session")
def xml_path(request, resource_root):
    configured = request.config.getoption("--xml-path")
    path = Path(configured) if configured else resource_root / "test.xml"
    if not path.exists():
        pytest.fail(f"指定的 XML 文件不存在: {path}")
    return path


@pytest.fixture(scope="session")
def events(xml_path):
    return parse_xml(str(xml_path), min_gift_price=0.0)


@pytest.fixture(scope="session")
def emoji_names(events):
    names: set[str] = set()
    for e in events:
        if not e.is_gift and e.text:
            for name in extract_emoji_names(e.text):
                names.add(name)
    return names


@pytest.fixture(scope="session")
def gift_names(events):
    return {e.gift_name for e in events if e.is_gift and e.gift_name}
