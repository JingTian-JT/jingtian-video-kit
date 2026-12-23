# 运行指南

使用 Python 3.10+ 和中文字体。优先复用已有环境，缺包时在用户选定的工具区建 venv，用该环境的 python -m pip install Pillow imageio-ffmpeg 。脚本优先使用环境变量 VIDEO_FFMPEG 指定的可执行文件，否则使用 imageio-ffmpeg 或 PATH 里的 ffmpeg。默认需要 libx264，支持 NVIDIA 的 FFmpeg 可设 VIDEO_ENCODER=h264_nvenc。字体自动寻找微软雅黑、苹方、Noto CJK，或用 --font 指向本地中文字体。命令从 Skill 目录执行，输出使用项目区新的绝对路径。

先运行 python scripts/render.py --demo --out "新演示目录" 。演示为合成提示音和虚构文字，不验证语音识别。请检查 video.mp4 与 review.html，必须放在一起。无须剪映、AI Cut 或会员。

## 真实素材

无字幕时可以另装 faster-whisper。使用现有本地多语模型目录，缺模型时说明下载大小和位置再选择。执行 python scripts/transcribe.py "原片路径" "模型目录" "新转写.json" 。输出以秒计，长音频将转写末尾与原长核对，静音和漏识别分开判断。角色由编导判断。

按 assets/example.json 写 UTF-8 计划，source 相对计划文件或用绝对路径。每段对应一个连续原声区间，start、end 为原片秒，J 主讲，S 来访者。captions 每项是相对本段起点的秒数及实际原话，首项从 0 开始。标题和 lines 为概括。示例只演示格式，换成真实素材时必须重新标时间。运行 python scripts/render.py "计划路径" --out "新版本目录" 。追加 --rough 仅出声音、SRT 和剪辑表。edl.json 依次为场景起点、成片字幕、成片与原音映射。

## 真人出镜

默认渲染器从音频或视频取声，生成信息卡，不保留原画。要保留真人，使用 --rough 后另写项目专用 FFmpeg 脚本。按 edl.json 第三项逐段读取 [成片起,成片止,角色,原片起,原片止,段号]，精确 trim、setpts=PTS-STARTPTS、fps=30 后 concat。优先保留原构图，必要时等比缩放加边。用 voice.wav 配音轨，按 captions.srt 加字幕，核对嘴形、首尾帧和封面。生成 video.mp4 后执行 python scripts/review.py "video.mp4的完整路径" "edl.json的完整路径" "新审片页.html" 。有第三方人脸时先处理授权和画面隐私。
