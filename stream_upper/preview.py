# -*- coding: utf-8 -*-
"""把点阵帧渲染成预览视频。

预览视频为正方形，边长为视频最大内切圆的直径。
每个像素按其位置对应的最近 LED 取色（极坐标最近邻），
并按 ring_fill 在相邻 LED 环带之间留出黑色空隙，模拟真实 LED 的间隔。
渲染时反变换 BRIGHTNESS 和 g(r)，再按 BT.709 编码，
使预览观感与原始视频一致。
通过 ffmpeg 管道编码为 mp4。
"""
import subprocess

import bt709
import numpy as np

import pattern
from ffmpeg_tools import FFMPEG

def _build_mapping(size, led_num, divide_num, ring_fill):
    """预览图每个像素 -> 对应的 (半径序号, LED 序号)

    Args:
        size (int): 预览图边长（像素）
        led_num (int): 一条半径上的 LED 数量
        divide_num (int): 圆周等分数量
        ring_fill (float): 每个 LED 环带的径向宽度 / 相邻 LED 的径向间距，
            取 0~1，1 表示环带相接无空隙

    Returns:
        tuple: (sector, led, mask)
            sector (np.ndarray): int32 数组 [size][size]，半径序号
            led (np.ndarray): int32 数组 [size][size]，LED 序号
            mask (np.ndarray): bool 数组 [size][size]，是否位于环带内
    """
    radius = size / 2
    yy, xx = np.mgrid[0:size, 0:size]
    dx = xx + 0.5 - radius
    dy = yy + 0.5 - radius
    r = np.hypot(dx, dy)
    theta = np.arctan2(-dy, dx) % (2 * np.pi)
    sector = np.rint(theta / (2 * np.pi) * divide_num).astype(np.int32) % divide_num

    u = r / radius * (led_num - 1)    # 以相邻 LED 的径向间距为单位
    led = np.clip(np.rint(u).astype(np.int32), 0, led_num - 1)
    mask = (r <= radius) & (np.abs(u - led) <= ring_fill / 2)
    return sector, led, mask

def write_preview(path, frames, led_num, divide_num, fps, source_width, source_height,
                  ring_fill):
    """把点阵帧编码为预览视频

    Args:
        path (str): 输出 mp4 路径
        frames (np.ndarray): 点阵帧 [帧数][divide_num][led_num][3]，uint8
        led_num (int): 一条半径上的 LED 数量
        divide_num (int): 圆周等分数量
        fps (int): 帧率
        source_width (int): 原始视频宽度，用于确定预览尺寸
        source_height (int): 原始视频高度
        ring_fill (float): 每个 LED 环带的径向宽度 / 相邻 LED 的径向间距
    """
    size = min(source_width, source_height) // 2 * 2    # 内切圆直径，保证为偶数
    sector, led, mask = _build_mapping(size, led_num, divide_num, ring_fill)
    sector = sector[mask]
    led = led[mask]
    undo = pattern.BRIGHTNESS * pattern.radial_factor(led_num)[led]    # 反变换系数

    proc = subprocess.Popen(
        [FFMPEG, "-v", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (size, size),
         "-r", str(fps), "-i", "pipe:0",
         "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-preset", "veryfast", "-movflags", "+faststart", path],
        stdin=subprocess.PIPE,
    )
    try:
        for frame in frames:
            img = np.zeros((size, size, 3), np.uint8)
            code = np.rint(frame[sector, led] / undo[:, None])
            img[mask] = bt709.TO_CODE[np.clip(code, 0, 255).astype(np.uint8)]
            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
        proc.wait()

    if proc.returncode != 0:
        raise RuntimeError("ffmpeg 编码预览视频失败: %s" % path)
