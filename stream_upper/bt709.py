# -*- coding: utf-8 -*-
"""BT.709 传输函数查找表。

WS2812 的 PWM 占空比与发光强度近似线性，而 SDR 视频使用 BT.709 传输函数编码。
直接拿视频码值驱动 LED 会让中间调明显偏亮，因此转换时先解码为线性光强；
预览时再按 BT.709 编码，使普通显示器上的观感与实际显示一致。
"""
import numpy as np

def to_linear(values):
    """BT.709 码值（0~255）-> 线性光强（0~255 浮点）

    Args:
        values (np.ndarray 或 int): BT.709 码值

    Returns:
        np.ndarray 或 float: 线性光强，与输入同形状
    """
    v = values / 255
    return 255 * np.where(v < 0.081, v / 4.5, ((v + 0.099) / 1.099) ** (1 / 0.45))

def to_code(values):
    """线性光强（0~255）-> BT.709 码值（0~255 浮点）

    Args:
        values (np.ndarray 或 int): 线性光强

    Returns:
        np.ndarray 或 float: BT.709 码值，与输入同形状
    """
    v = values / 255
    return 255 * np.where(v < 0.018, v * 4.5, 1.099 * v ** 0.45 - 0.099)

TO_LINEAR = to_linear(np.arange(256))                           # 码值 -> 线性光强
TO_CODE = np.rint(to_code(np.arange(256))).astype(np.uint8)     # 线性光强 -> 码值
