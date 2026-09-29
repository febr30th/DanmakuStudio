# 正式版发布验收

候选包只用于验收。人工项目完成后，再固定最终提交、创建正式标签并发布。

## 自动化检查

```powershell
.\test.ps1 -Venv .venv-build -NoSetup
.\.venv-build\Scripts\python.exe -m ruff check src tests verify_release.py
node .venv-build/Lib/site-packages/pyright/dist/index.js --pythonpath .venv-build/Scripts/python.exe src
.\build_exe.ps1 -SkipInstall
```

`-NoSetup` / `-SkipInstall` 要求已有环境与锁文件一致。首次使用执行 `setup.ps1` / `build_exe.ps1`，不要跳过安装。

默认测试生成临时 XML、Emoji 和礼物 PNG，不依赖私有 `source/` 或 `assets/`。仍可使用 `--xml-path` 或 `DANMAKU_XML` 检查外部 XML 和仓库 `assets/` 的完整性；指定文件不存在时明确失败。

真实 FFmpeg 测试覆盖 XML/LRC 可见弹幕、分段顺序和时间偏移、五种输出容器、无音轨、取消后的旧输出保护和重试、CLI 退出码、缺少外部工具、损坏视频、输入覆盖保护、不兼容片段和可用的硬件编码路径。硬件不可用时该项跳过，不能算通过。自动回退到 CPU 的分支另用模拟硬件不可用验证。

## 解压后候选 EXE 复验

保留整个应用文件夹。Python 仅是开发验收脚本所需，用户运行 EXE 不需要 Python。

```powershell
.\.venv-build\Scripts\python.exe verify_release.py --exe "release\候选包\DanmakuStudio.exe" --output "release\新的验收目录" --duration 600
```

输出目录必须尚不存在。脚本从另一个工作目录启动 EXE，执行 XML 和 LRC 两轮 CPU 压制，检查 H.264/AAC、时长、完整解码、弹幕出现前后及末尾画面、输入完整性和临时文件清理。保存合成输入、字幕、成品、预览 PNG 和 `verification.json`，可直接用于人工观看。

合成素材为 640×360、10 fps、每秒一条弹幕；10 分钟合成测试不能代替数小时真实直播、高分辨率、高弹幕密度的压力测试，也不证明音画主观同步或其他机器的兼容性。

## v0.1.0 人工验收记录

2026-09-29，用户确认全部人工项已验证；此前已明确确认另一台 Windows 的 CPU 自动回退、成品画面、声音及弹幕正常。以下为用户报告的结果，未提供具体测试机器、驱动或录像参数。本机自动化 QSV 仍因硬件不可用而跳过，与人工确认分别记录。

| 项目 | 操作及预期 | 结果 |
| --- | --- | --- |
| 干净 Windows | 不安装 Python/Qt；安装 FFmpeg 后解压运行，正常完成压制；记录系统版本 | 用户确认通过 |
| 字体、弹幕与声音 | 播放验收目录的 XML/LRC 成品，检查中文、文字布局、声音及时间提示；使用自己的 Emoji/礼物资源补验 | 用户确认通过 |
| 实际长录像 | 使用接近日常时长和分辨率的录像；抽查开头、片段交界、末尾的音画与弹幕同步，观察内存和磁盘 | 用户确认通过 |
| Intel QSV | 在有可用 Intel 编码硬件的电脑选择 QSV，完成真实压制并播放 | 用户确认通过 |
| 显示与窗口 | 常用 DPI/多显示器下检查窗口；最小化后等待完成，再恢复检查结果弹窗位置 | 用户确认通过 |
| 输出目录 | 确认固定目录/跟随首段目录符合习惯；重启后恢复，删除旧目录后合理回退 | 用户确认通过 |
| 取消与重试 | 在界面中取消任务，确认可再次开始，没有遗留 FFmpeg 进程 | 用户确认通过 |
| 时间轴规则 | 用真实的同名分段字幕及不等数量字幕确认自动匹配符合预期 | 用户确认通过 |

## 发布前收尾

- 确认 README 的 SDR 8-bit CFR 限制及硬件验证范围。
- 固定最终提交；若有代码变化，重新构建并复验新包。
- 应用包附 LICENSE、使用说明和对应源码；记录依赖、Python、FFmpeg、操作系统与驱动版本。
- 校验 ZIP SHA-256，核对版本号、标签、发布说明和对应源码一致。
- 人工验收已由用户确认完成；正式包仍须从固定提交构建并复验。
