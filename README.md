# DanmakuStudio

[中文](README.md) | [English](README.en.md)

图形化弹幕/LRC 压制工具。它可以将一段或多段直播录像与弹幕 XML/LRC 合成，以半透明圆角气泡形式将弹幕永久烧录到视频中。

## 特性

- **图形化素材编排** - 一次选择一个或多个视频，确认后输出一个成品
- **自动匹配字幕** - 自动寻找同目录下同名 XML/LRC 字幕；XML 和 LRC 同时存在时优先选择 XML
- **XML/LRC 支持** - XML 支持普通弹幕与礼物弹幕；LRC 支持时间轴文本，并尽量识别常见导出格式中的用户名
- **双区布局** - 礼物区和文本弹幕区独立布局，互不干扰
- **空间驱动布局** - 弹幕从底部向上堆叠，含碰撞检测，尽量避免互相遮挡
- **阻尼动画** - 弹幕/礼物位移带平滑插值过渡
- **Emoji/礼物图片加载** - 可按需从 `assets/` 加载 Emoji 和礼物 PNG 图片
- **字体回退** - 多字体族链式匹配，未覆盖字符自动尝试系统字体回退
- **FFmpeg 编码** - 支持自动检测 GPU / QSV / CPU 编码路径；自动模式下无可用硬件编码时回退到 CPU

## 环境要求

### 源码运行

- Python >= 3.13
- FFmpeg / ffprobe 可在命令行中直接运行
- 依赖包：`lxml` `PySide6` `loguru` `tqdm` `pyyaml`

### EXE 运行

打包后的 `DanmakuStudio.exe` 不需要用户额外安装 Python，但需要：

- Windows 系统
- 保留整个 `dist\DanmakuStudio\` 文件夹，不要只复制单个 exe
- `ffmpeg.exe` 和 `ffprobe.exe` 可被程序找到

推荐把 FFmpeg 的 `bin` 目录加入系统环境变量 `Path`。可以用下面命令验证：

```powershell
ffmpeg -version
ffprobe -version
```

如果要使用 NVIDIA GPU 编码，还需要显卡驱动正常，并且 FFmpeg 支持 `h264_nvenc`：

```powershell
ffmpeg -hide_banner -encoders | findstr nvenc
```

如果没有可用硬件编码，自动模式会回退到 CPU 编码；手动选择 GPU 或 QSV 时，硬件/FFmpeg 不支持会报错。

## 格式限制说明

当前版本主要面向常见 SDR 8-bit 恒定帧率视频。程序会按检测到的单一帧率生成弹幕帧，并输出 H.264 8-bit 视频（CPU/NVENC 为 `yuv420p`，QSV 为 `nv12`）。

对于 VFR（可变帧率）视频，长时间压制可能出现弹幕时间轻微偏移。对于 HDR、10-bit 或宽色域视频，输出可能丢失 HDR、高位深或色彩元数据，画面亮度与色彩观感可能发生变化。

如需尽量稳定的结果，建议先将素材转为 SDR 8-bit CFR 视频后再压制。

## 安装

### Windows 一键初始化（推荐）

```bash
git clone https://github.com/febr30th/DanmakuStudio.git
cd DanmakuStudio
```

在 PowerShell 中运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

请先安装 uv 0.12.17+（例如 `python -m pip install uv==0.12.17`）。脚本会优先寻找当前用户通过 python.org 安装的 Python 3.13+，创建或同步 `.venv`，严格按 `uv.lock` 安装运行、测试和构建依赖。安装完成前还会验证 PySide6/Qt 能否正常导入。需要指定 Python 路径时，可增加 `-Python "C:\path\to\python.exe"`。

FFmpeg 和 ffprobe 是外部运行依赖，不会下载到仓库；如果它们不在 `Path` 中，安装结束时会显示警告。

完成初始化后，可以分别用一条命令运行测试或 GUI：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\test.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_gui.ps1
```

`test.ps1` 和 `run_gui.ps1` 默认都会先调用 `setup.ps1` 同步环境。测试临时文件写入仓库内每次独立且已忽略的 `.pytest-tmp-*/` 目录，不会依赖系统临时目录权限，也不会被上一次异常中断遗留的临时目录阻塞。

### 手动安装

使用锁文件安装全部依赖，再使用已锁定的构建后端安装项目：

```powershell
uv sync --locked --all-groups --no-install-project
uv sync --locked --all-groups --no-build-isolation
```

安装、测试、GUI 启动和打包脚本都使用这份锁文件。`test.ps1` 默认先同步；`-NoSetup` 和打包的 `-SkipInstall` 只校验环境，版本漂移或锁文件过期时会失败，不会静默继续。同步会移除锁文件之外的包，请使用项目专用虚拟环境。

更新依赖时，显式运行 `uv lock --upgrade-package 包名`，提交 `pyproject.toml` 和 `uv.lock` 的相关变化，然后重新测试、打包。普通安装不会自动升级依赖。

## 快速开始

### 图形界面

Windows 推荐使用仓库脚本：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_gui.ps1
```

也可以在已安装依赖或已激活虚拟环境后直接运行模块：

```bash
python -m danmakustudio.gui
```

安装项目后还可以使用命令入口：

```bash
danmakustudio-gui
```

也可以无参数运行 `danmakustudio` 打开图形界面：

```bash
danmakustudio
```

点击“选择视频与弹幕…”会直接打开素材确认窗口：首次打开时左右列表为空，再次打开时保留当前已经选择的视频、弹幕和输出路径。窗口左侧管理视频，右侧管理弹幕；两侧都可以独立添加、删除和调整顺序。后续添加视频时也会自动寻找并加入该视频的同名弹幕文件。

支持的视频扩展名：

```text
.mp4 .flv .mkv .avi .mov .ts .webm
```

输出支持 `.mp4`、`.flv`、`.mkv`、`.avi` 和 `.mov`。输出音频会编码为
AAC 192 kbps，避免输入音频编码与输出容器不兼容导致压制失败。

支持的字幕扩展名：

```text
.xml .lrc
```

例如：

```text
视频.mp4
视频.xml
视频.lrc
```

如果同名 XML 和 LRC 同时存在，程序会优先选择 XML。

选择多个视频时会直接合并为一个成品，不再创建多条任务。界面不显示额外的时间轴模式选项：

- 一份完整字幕：字幕从最终成品的 `00:00` 开始。
- 多份弹幕：程序会自动整理并全部加入最终成品，不会因为两侧文件数量不同而阻止下一步。

自动时间轴规则：只有一份字幕时，使用完整成品时间轴；字幕为多份且数量不超过视频数量时，按分段处理，同名优先匹配，其余按列表顺序填入空余视频位置，未匹配片段不添加弹幕；字幕数量超过视频数量时，所有字幕按原始时间戳合并，不逐份累加时长。

视频和弹幕可以来自不同文件夹。只有视频或弹幕为空时不能进入下一步。

合并开始前会通过 ffprobe 检查所有视频片段的分辨率和音视频流参数；发现不兼容时会停止该任务并列出差异类型。片段报告帧率不同不会阻止任务：程序使用首段视频的报告帧率生成弹幕层，并按所有片段的总时长计算覆盖范围，不会缩放视频、统一帧率或预先转码。VFR 或帧率差异较大的长视频仍可能出现少量弹幕时间偏移。

压制过程中可以点击“取消任务”。确认后程序会停止 FFmpeg，放弃未完成的输出并删除临时视频和 concat 清单；已选择的素材会保留，可以直接重新开始。

“选择视频与弹幕”窗口底部独立设置“输出文件名”（含扩展名）和“输出文件夹”。文件名沿用输入视频自动命名规则，也可手动修改；文件夹可输入或通过“浏览…”选择，修改文件夹不会影响自动命名。点击“下一步”确认后记住输出目录。

输出位置会在重启后保留：如果上一次输出目录与第一段视频的目录相同，新任务会跟随第一段视频的目录；尚未选择视频时，目录选择窗口从上次输出目录打开。否则，新任务默认使用上次选择的输出目录。记忆的目录已不存在时会回退到可用的输入目录或程序目录。

处理成功或因输出已存在而跳过时，结果弹窗提供“打开输出文件夹”。主窗口最小化期间完成的结果会暂存，恢复主窗口后再居中显示，避免在屏幕角落弹出。

### 命令行

```bash
danmakustudio source/视频.mp4 source/弹幕.xml
danmakustudio source/视频.mp4 source/字幕.lrc
```

指定编码模式和输出路径：

```bash
danmakustudio source/视频.mp4 source/弹幕.xml --encode gpu -o output.mp4 -f
```

使用自定义配置文件：

```bash
danmakustudio source/视频.mp4 source/弹幕.xml -c danmakustudio.yaml
```

## 配置

通过 `danmakustudio.yaml` 调整行为。

配置优先级：

```text
命令行指定的配置文件 > 当前目录 danmakustudio.yaml > 用户目录 danmakustudio.yaml > 内置默认值
```

如果显式指定的配置文件不存在或结构不合法，程序会直接报错，不会继续回退到其它配置文件。

源码运行时，程序会读取当前工作目录下的 `danmakustudio.yaml`；EXE 运行时，图形界面会优先使用 exe 同目录下的 `danmakustudio.yaml`，用户可以直接编辑。

下表中，“随项目配置值”来自当前仓库中的 `danmakustudio.yaml`；删除该文件或删除某个字段后，对应字段会回退到“内置默认值”。

### 布局样式 (style)

| 参数                        | 随项目配置值 | 内置默认值 | 说明              |
| ------------------------- | ------ | ----- | --------------- |
| `danmaku_x`               | 10     | 30    | 弹幕起始 X 坐标（像素）   |
| `layer_width_extra`       | 100    | 100   | 渲染层额外宽度（像素）     |
| `bubble_padding_x`        | 14     | 14    | 气泡水平内边距（像素）     |
| `bubble_padding_y`        | 5      | 5     | 气泡垂直内边距（像素）     |
| `bubble_row_gap`          | 5      | 5     | 气泡内多行文本的行间距（像素） |
| `bubble_vertical_gap`     | 4      | 4     | 弹幕气泡之间的垂直间距（像素） |
| `bubble_multiline_radius` | 10.0   | 14.0  | 多行气泡圆角半径（像素）    |
| `gift_spacing`            | 6      | 6     | 礼物图标间距（像素）      |
| `emoji_spacing`           | 4      | 4     | Emoji 间距（像素）    |
| `font_size`               | 18     | 25    | 字体大小（pt）        |
| `fade_out_zone`           | 20.0   | 30.0  | 文本弹幕淡出区域高度（像素）  |

### 布局比例 (ratio)

| 参数                 | 随项目配置值 | 内置默认值 | 说明         |
| ------------------ | ------ | ----- | ---------- |
| `max_text_rows`    | 8      | 4     | 文本弹幕最多显示行数 |
| `max_gift_rows`    | 2      | 2     | 礼物弹幕最多显示行数 |
| `text_width_ratio` | 0.8    | 0.8   | 文本弹幕最大宽度比例 |
| `bottom_margin`    | 12     | 22    | 底部边距（像素）   |

### 动画参数 (animation)

| 参数                      | 随项目配置值 | 内置默认值 | 说明                           |
| ----------------------- | ------ | ----- | ---------------------------- |
| `text_damping_factor`   | 0.1    | 0.25  | 文本弹幕移动阻尼系数（0~1，越大越快）         |
| `gift_damping_factor`   | 0.1    | 0.25  | 礼物弹幕移动阻尼系数（0~1，越大越快）         |
| `text_spawn_interval`   | 0.5    | 0.5   | 文本弹幕发射间隔（秒）                  |
| `text_spawn_batch_size` | 3      | 3     | 文本弹幕每次发射数量                   |
| `gift_spawn_interval`   | 0.5    | 0.5   | 礼物弹幕发射间隔（秒）                  |
| `gift_spawn_batch_size` | 2      | 2     | 礼物弹幕每次发射数量                   |
| `gift_dwell_time`       | 5.0    | 5.0   | 礼物停留时间（秒），`null` 表示永不因停留时间过期 |
| `min_gift_price`        | 0.0    | 1.0   | 最低礼物价格过滤（元）                  |

### 编码参数 (encode)

当前 `danmakustudio.yaml` 中的编码参数处于注释状态，因此使用内置默认值。

| 参数                        | 内置默认值    | 说明                                 |
| ------------------------- | -------- | ---------------------------------- |
| `gpu_preset`              | "p5"     | NVIDIA NVENC 预设（p1~p7，越大越慢、质量越好）   |
| `gpu_cq`                  | 15       | NVIDIA NVENC QP 质量（0~51，越小越好、文件越大） |
| `qsv_preset`              | "slow"   | Intel QSV 预设（越慢通常质量越好）             |
| `qsv_quality`             | 18       | Intel QSV 质量（0~51，越小越好、文件越大）       |
| `cpu_preset`              | "medium" | libx264 预设（越慢压缩效率越好）               |
| `cpu_crf`                 | 18       | libx264 CRF 质量（0~51，越小越好、文件越大）     |
| `cpu_min_reserve_threads` | 2        | CPU 编码保留线程数                        |

### 系统参数 (system)

当前 `danmakustudio.yaml` 中的系统参数处于注释状态，因此使用内置默认值。

| 参数                      | 内置默认值    | 说明                          |
| ----------------------- | -------- | --------------------------- |
| `pipe_buffer_size`      | 10000000 | 管道缓冲区大小（字节）                 |
| `ffmpeg_timeout`        | 10       | FFmpeg/ffprobe 检测与元数据读取超时（秒）  |
| `stderr_thread_timeout` | 5        | 错误日志线程超时（秒）                 |
| `video_alignment`       | 2        | 视频尺寸对齐到偶数，避免 1080 被放大到 1088 |

## 打包

项目根目录提供一键打包脚本。干净 clone 中执行时，脚本会创建独立的 `.venv-build`，按同一份锁文件安装运行、测试和构建依赖，先在该环境运行完整测试，通过后再根据 `DanmakuStudio.spec` 打包：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build_exe.ps1
```

打包完成后，脚本会自动启动生成的 EXE，验证 Qt DLL、Windows 平台插件、主窗口创建和事件循环；检查失败时打包命令会报错。构建时隔离 DLL 搜索路径，避免混入 Anaconda、Poppler 等工具的同名 DLL。

如果只想验证打包依赖和入口是否可用、但不生成 exe：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build_exe.ps1 -CheckOnly
```

如果打包在 `import PySide6.QtCore` 时报 DLL 加载失败，先查看日志中的 `Base Python`。已有的 `.venv-build` 可能来自不兼容的 Anaconda/Conda Python。重新执行上面的命令（不加 `-SkipInstall`，不加 `-Python`）会优先选择 python.org Python 并同步构建环境；也可以用 `-Python "C:\path\to\python.exe"` 明确指定 python.org 解释器。仅同步依赖版本或使用 `-SkipInstall` 不会修复解释器来源不兼容的问题。

打包完成后，可执行文件位于：

```text
dist\DanmakuStudio\DanmakuStudio.exe
```

发布时请保留整个 `dist\DanmakuStudio\` 文件夹。程序仍依赖系统中的 FFmpeg / ffprobe。

不要运行 `build\DanmakuStudio\DanmakuStudio.exe`；它是 PyInstaller 的中间产物。最终程序是 `dist\DanmakuStudio\DanmakuStudio.exe`。

依赖锁定不包含系统 Python、FFmpeg、显卡驱动和操作系统；正式发布仍需记录这些版本。

## 处理流程

```text
字幕解析 -> 资源加载 -> 视频信息获取 -> 弹幕布局计算 -> 逐帧渲染 -> FFmpeg 合成
```

1. 解析 XML/LRC 字幕；XML 会提取 `<d>` 和 `<gift>` 标签，LRC 会解析时间轴文本
2. 加载 Emoji 和礼物图片资源，按需加载字体
3. 通过 ffprobe 获取视频宽高、帧率、总帧数
4. 预创建弹幕对象，计算布局参数
5. 构建 FFmpeg 编码命令，自动检测 GPU / QSV / CPU 编码路径
6. 逐帧渲染弹幕气泡图层，通过管道送入 FFmpeg，输出压制视频

## 项目结构

```text
DanmakuStudio/
├── src/danmakustudio/        # 核心包
│   ├── cli.py                # CLI 入口
│   ├── gui.py                # 图形界面入口
│   ├── batch.py              # 单一成品任务与字幕匹配
│   ├── config/               # 配置模块
│   ├── core/                 # 压制流程编排
│   ├── encode/               # FFmpeg 进程管理
│   ├── input/                # XML/LRC 字幕解析
│   ├── layout/               # 布局计算、活跃弹幕状态
│   ├── render/               # 气泡渲染、图片资源加载
│   └── utils/                # 工具函数与输入输出校验
├── tests/                    # 测试
├── DanmakuStudio.spec        # PyInstaller 打包配置
├── setup.ps1                 # 一键安装运行与开发依赖
├── test.ps1                  # 一键运行测试
├── run_gui.ps1               # 一键启动 GUI
├── build_exe.ps1             # 一键打包 / 打包前检
├── scripts/_common.ps1       # PowerShell 公共辅助函数
├── danmakustudio.yaml        # 默认配置文件
├── pyproject.toml
├── uv.lock
├── LICENSE
└── README.md
```

`assets/` 目录为可选资源目录，通常用于存放 Emoji、礼物图片或字体文件；当前干净仓库不包含具体素材资源。

## 许可证

本项目沿用 GPLv3 发布，详见仓库根目录的 `LICENSE` 文件。由于本项目基于 GPLv3 代码修改，分发修改版时也应保留 GPLv3、保留版权与许可声明，并公开对应源代码。



## 致谢

本项目基于 [cerulean26/DanmakuPro](https://github.com/cerulean26/DanmakuPro) 修改。感谢原项目提供的弹幕压制基础实现。

## 发布验收

自动化检查、候选包复验命令和人工验收清单见 [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)。
