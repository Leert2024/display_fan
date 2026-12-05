# -*- coding: utf-8 -*-
"""视频帧 -> LED 点阵数组。

圆被 divide_num 条半径等分，每条半径上有 led_num 个 LED（含圆心），
输出排列为 [半径序号][LED 序号][RGB]，从 x 轴开始逆时针。
最终亮度 = BRIGHTNESS * g(r) * f(rgb)：g 补偿 POV 曝光量随半径的变化，
f 把 BT.709 码值解码为线性光强，BRIGHTNESS 为全局亮度系数。
"""
import bt709
import numpy as np

BRIGHTNESS = 0.25    # 全局亮度系数（0~1），按实际观感调整

# 串口控制字符 -> 替换值（0x55 包尾、0xAA 帧尾、0x04 流结束）
CTRL_REPLACE = ((0x55, 0x54), (0xAA, 0xA9), (0x04, 0x03))

def radial_factor(led_num):
    """亮度补偿系数 g 随 LED 序号线性增大

    Args:
        led_num (int): 一条半径（含圆心）上的 LED 数量

    Returns:
        np.ndarray: float64 数组 [led_num]，g = (j+1)/led_num
    """
    return (np.arange(led_num) + 1) / led_num

def build_sampler(width, height, led_num, divide_num):
    """根据视频尺寸与 LED 布局生成采样参数

    Args:
        width (int): 视频宽度（像素）
        height (int): 视频高度（像素）
        led_num (int): 一条半径（含圆心）上的 LED 数量
        divide_num (int): 圆周等分数量

    Returns:
        tuple: (xs, ys, factor)
            xs, ys (np.ndarray): int32 数组 [divide_num][led_num][9]，
                每个 LED 的 3x3 邻域像素坐标（已裁剪到图像范围内）
            factor (np.ndarray): float64 数组 [divide_num][led_num]，
                亮度补偿系数 g，随 LED 序号由 1/led_num 线性增大到 1
    """
    cx, cy = width / 2, height / 2
    radius = min(width, height) / 2
    theta = 2 * np.pi * np.arange(divide_num)[:, None] / divide_num
    r = np.arange(led_num)[None, :] * radius / (led_num - 1)
    x = cx + r * np.cos(theta)
    y = cy - r * np.sin(theta)
    xi = np.rint(x).astype(np.int32)
    yi = np.rint(y).astype(np.int32)

    offsets = np.array([(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)], dtype=np.int32)
    xs = np.clip(xi[:, :, None] + offsets[:, 0], 0, width - 1)
    ys = np.clip(yi[:, :, None] + offsets[:, 1], 0, height - 1)

    # POV 曝光量与半径近似成反比，g 随半径线性增大；
    # 以相邻 LED 间距作为视觉暂留的等效模糊尺度，圆心处保留 1/led_num
    factor = np.tile(radial_factor(led_num), (divide_num, 1))
    return xs, ys, factor

def frame_to_rows(frame, sampler):
    """单帧图像 -> 点阵数组

    Args:
        frame (np.ndarray): RGB 图像，形状 (height, width, 3)，uint8
        sampler (tuple): build_sampler 的返回值

    Returns:
        np.ndarray: 点阵数组 [divide_num][led_num][3]，uint8
    """
    xs, ys, factor = sampler
    sub = frame[ys, xs].astype(np.uint32)   # [divide_num][led_num][9][3]
    color = sub.sum(axis=2) // 9            # 3x3 邻域平均（BT.709 码值）
    light = bt709.TO_LINEAR[color]          # 解码为线性光强
    out = np.rint(light * factor[:, :, None] * BRIGHTNESS)
    return np.clip(out, 0, 255).astype(np.uint8)

def escape_ctrl(data):
    """替换点阵数据中会被当作串口控制字符的字节

    串口协议用 0x55 表示包尾、0xAA 表示帧尾、0x04 表示流结束，
    负载中若出现这些字节会造成解析混淆，故替换为相邻的值。

    Args:
        data (np.ndarray): 点阵数据（任意形状，uint8）

    Returns:
        np.ndarray: 替换后的点阵数据（与输入同形状，uint8）
    """
    out = data.copy()
    for src, dst in CTRL_REPLACE:
        out[data == src] = dst
    return out
