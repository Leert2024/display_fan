# -*- coding: utf-8 -*-
"""定位 ffmpeg / ffprobe 可执行文件。"""
import shutil

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
FFPLAY = shutil.which("ffplay")

if FFMPEG is None or FFPROBE is None:
    raise RuntimeError("未找到 ffmpeg/ffprobe，请安装后加入 PATH")
