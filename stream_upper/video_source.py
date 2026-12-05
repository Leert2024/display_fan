# -*- coding: utf-8 -*-
"""通过 ffmpeg 按指定帧率读取视频帧。"""
import json
import subprocess

import numpy as np

from ffmpeg_tools import FFMPEG, FFPROBE

def probe_size(path):
    """读取视频宽高

    Args:
        path (str): 视频路径

    Returns:
        tuple: (width, height)，单位为像素
    """
    out = subprocess.check_output([
        FFPROBE, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "json", path,
    ])
    stream = json.loads(out)["streams"][0]
    return int(stream["width"]), int(stream["height"])

def read_frames(path, fps):
    """按固定帧率逐帧读取视频

    Args:
        path (str): 视频路径
        fps (int): 目标帧率，由 ffmpeg 负责丢帧/补帧

    Yields:
        np.ndarray: RGB 图像，形状 (height, width, 3)，uint8
    """
    width, height = probe_size(path)
    proc = subprocess.Popen(
        [FFMPEG, "-v", "error", "-i", path, "-vf", "fps=%d" % fps, "-an", "-sn",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"],
        stdout=subprocess.PIPE,
    )
    frame_size = width * height * 3
    try:
        while True:
            buf = proc.stdout.read(frame_size)
            if len(buf) < frame_size:
                break
            yield np.frombuffer(buf, np.uint8).reshape(height, width, 3)
    finally:
        proc.stdout.close()
        proc.wait()

    if proc.returncode != 0:
        raise RuntimeError("ffmpeg 读取视频失败: %s" % path)
