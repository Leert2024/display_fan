# -*- coding: utf-8 -*-

import json
import os
import sys

import numpy as np

import fanv
import pattern
import preview
import video_source

CFG = "config.json"
OUT_DIR = "output"          # .fanv 输出文件夹
PREVIEW_DIR = "preview"     # 预览视频输出文件夹
RING_FILL = 0.5             # 预览视频中圆环的填充比例，0~1

def load_config():
    with open(CFG, encoding="utf-8") as f:
        cfg = json.load(f)
    return (cfg["led_num"], cfg["divide_num"], cfg["fps"], cfg["video_files"], cfg["do_save_preview"])

def convert(src, led_num, divide_num, fps):
    """单个视频 -> 点阵帧数组与视频尺寸（点阵数据已替换控制字符）。"""
    width, height = video_source.probe_size(src)
    sampler = pattern.build_sampler(width, height, led_num, divide_num)
    frames = [pattern.frame_to_rows(frame, sampler)
              for frame in video_source.read_frames(src, fps)]
    if not frames:
        raise RuntimeError("视频中没有可读取的帧: %s" % src)
    return pattern.escape_ctrl(np.stack(frames)), width, height

def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")    # Windows 控制台默认 GBK，统一为 UTF-8

    led_num, divide_num, fps, video_files, do_save_preview = load_config()
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)

    for src in video_files:
        frames, width, height = convert(src, led_num, divide_num, fps)
        stem = os.path.splitext(os.path.basename(src))[0]

        fanv_path = os.path.join(OUT_DIR, stem + ".fanv")
        fanv.write_fanv(fanv_path, frames, led_num, divide_num, fps)
        print(f"{src} -> {fanv_path}（{len(frames)} 帧，{frames.nbytes} 字节）")

        if do_save_preview:
            data, meta = fanv.read_fanv(fanv_path)
            preview_path = os.path.join(PREVIEW_DIR, stem + "_preview.mp4")
            preview.write_preview(preview_path, data, meta["led_num"], meta["divide_num"],
                                  meta["fps"], width, height, RING_FILL)
            print(f"预览视频: {preview_path}")

if __name__ == "__main__":
    main()
