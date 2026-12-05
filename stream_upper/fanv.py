# -*- coding: utf-8 -*-
"""`.fanv` 视频点阵文件格式的读写。

文件由 16 字节文件头和逐帧数据组成，均为小端：

    偏移  长度  内容
    0     4     魔数 "FANV"
    4     1     版本号（当前为 1）
    5     1     led_num
    6     2     divide_num
    8     1     fps
    9     1     flags（0 表示原始 RGB888）
    10    2     保留
    12    4     帧数 frame_count

每帧固定 divide_num*led_num*3 字节，排列为
[半径序号][LED 序号][RGB]，与 pattern.c 中的数组顺序一致。
数据中会与串口控制字符冲突的字节（0x55、0xAA、0x04）已在转换时
替换为 0x54、0xA9、0x03。
"""
import struct

import numpy as np

MAGIC = b"FANV"
VERSION = 1
HEADER = struct.Struct("<4sBBHBBHI")
FLAG_RAW_RGB888 = 0

def write_fanv(path, frames, led_num, divide_num, fps):
    """把点阵帧写入 .fanv 文件

    Args:
        path (str): 输出文件路径
        frames (np.ndarray): 点阵帧 [帧数][divide_num][led_num][3]，uint8
        led_num (int): 一条半径上的 LED 数量
        divide_num (int): 圆周等分数量
        fps (int): 帧率
    """
    with open(path, "wb") as f:
        f.write(HEADER.pack(MAGIC, VERSION, led_num, divide_num, fps,
                            FLAG_RAW_RGB888, 0, len(frames)))
        f.write(frames.tobytes())

def read_fanv(path):
    """读取 .fanv 文件

    Args:
        path (str): 文件路径

    Returns:
        tuple: (frames, meta)
            frames (np.ndarray): 点阵帧 [帧数][divide_num][led_num][3]，uint8
            meta (dict): 文件头信息，含 led_num、divide_num、fps、frame_count
    """
    with open(path, "rb") as f:
        raw = f.read()
    magic, version, led_num, divide_num, fps, flags, _reserved, frame_count = HEADER.unpack_from(raw)
    if magic != MAGIC:
        raise ValueError("不是 fanv 文件: %s" % path)
    if version != VERSION:
        raise ValueError("不支持的 fanv 版本: %d" % version)
    if flags != FLAG_RAW_RGB888:
        raise ValueError("不支持的 fanv 编码方式: %d" % flags)

    frame_size = divide_num * led_num * 3
    data = np.frombuffer(raw, np.uint8, count=frame_count * frame_size, offset=HEADER.size)
    if data.size != frame_count * frame_size:
        raise ValueError("fanv 数据长度不足: %s" % path)

    frames = data.reshape(frame_count, divide_num, led_num, 3)
    meta = {"led_num": led_num, "divide_num": divide_num, "fps": fps, "frame_count": frame_count}
    return frames, meta
