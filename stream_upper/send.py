# -*- coding: utf-8 -*-
"""把 .fanv 点阵文件按串口消息格式发送给单片机。

消息格式：
    小包 = led_num*3 字节 + 0x55 0x55
    一帧 = divide_num 个小包 + 0xAA 0xAA
    全部帧发送完毕后发送 3 个 0x04（EOT），通知下位机清屏。
包尾、帧尾各重复两次，下位机收到一次即生效，可容忍丢失一个。
负载中的 0x55、0xAA、0x04 已在转换时替换为 0x54、0xA9、0x03。
"""
import json
import os
import subprocess
import sys
import time

import serial
from serial.tools import list_ports
from tqdm import tqdm

import fanv
from ffmpeg_tools import FFPLAY

CFG = "config.json"
PKT_TAIL = b"\x55\x55"      # 包尾
FRAME_TAIL = b"\xaa\xaa"    # 帧尾
EOT = b"\x04\x04\x04"
AUDIO_START_DELAY = 0.2     # 启动声音到开始发送的等待时间（补偿 ffplay 启动耗时）

def load_config():
    with open(CFG, encoding="utf-8") as f:
        cfg = json.load(f)
    return (cfg["send_file"], cfg["serial_baud"],
            cfg["do_play_audio"], cfg["video_files"])

def find_video(send_file, video_files):
    """按文件名主干查找 .fanv 对应的源视频

    Args:
        send_file (str): .fanv 文件路径
        video_files (list): config.json 中的视频路径列表

    Returns:
        str 或 None: 对应的视频路径，找不到时为 None
    """
    stem = os.path.splitext(os.path.basename(send_file))[0]
    for path in video_files:
        if os.path.splitext(os.path.basename(path))[0] == stem and os.path.exists(path):
            return path
    return None

def start_audio(video):
    """用 ffplay 播放视频声音（不显示画面）

    Args:
        video (str 或 None): 视频路径，None 表示找不到对应视频

    Returns:
        subprocess.Popen 或 None: 播放进程
    """
    if video is None:
        print("未找到与 .fanv 对应的视频，跳过声音播放")
        return None
    if FFPLAY is None:
        print("未找到 ffplay，跳过声音播放")
        return None

    print(f"播放声音: {video}")
    return subprocess.Popen(
        [FFPLAY, "-nodisp", "-vn", "-autoexit", "-nostats", "-loglevel", "error", video])

def stop_audio(proc):
    """等待声音播放结束，超时则终止"""
    if proc is None:
        return
    try:
        proc.wait(timeout=1.0)
    except subprocess.TimeoutExpired:
        proc.terminate()
        proc.wait()

def choose_port():
    """列出当前可用的串口并让用户选择

    Returns:
        str: 选择的串口名，如 COM3
    """
    ports = list_ports.comports()
    if not ports:
        return input("未检测到串口，请输入串口名（如 COM3）: ").strip()

    for k, port in enumerate(ports):
        print(f"{k}: {port.device} - {port.description}")

    while True:
        choice = input("选择串口序号（直接回车选 0）: ").strip()
        if choice == "":
            return ports[0].device
        if choice.isdigit() and int(choice) < len(ports):
            return ports[int(choice)].device
        print("输入无效，请重新输入")

def frame_payload(frame, led_num, divide_num):
    """一帧点阵 -> 串口字节流（每 led_num*3 字节加一个包尾，帧末加帧尾）

    Args:
        frame (np.ndarray): 单帧点阵 [divide_num][led_num][3]，uint8
        led_num (int): 一条半径上的 LED 数量
        divide_num (int): 圆周等分数量

    Returns:
        bytes: 该帧的完整串口数据
    """
    body = frame.tobytes()
    step = led_num * 3
    out = bytearray()
    for k in range(divide_num):
        out += body[k * step:(k + 1) * step]
        out += PKT_TAIL
    out += FRAME_TAIL
    return bytes(out)

def send_frames(ser, frames, led_num, divide_num, fps):
    """按 fps 逐帧发送点阵数据，全部发完后发送 EOT

    Args:
        ser (serial.Serial): 已打开的串口
        frames (np.ndarray): 点阵帧 [帧数][divide_num][led_num][3]，uint8
        led_num (int): 一条半径上的 LED 数量
        divide_num (int): 圆周等分数量
        fps (int): 帧率

    Returns:
        float: 发送耗时（秒）
    """
    start = time.perf_counter()
    with tqdm(total=len(frames), desc="播放", unit="帧", file=sys.stdout) as pbar:
        for i, frame in enumerate(frames):
            ser.write(frame_payload(frame, led_num, divide_num))

            # 按帧起始时刻对齐，发送较慢时不等待
            delay = start + (i + 1) / fps - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            pbar.update(1)

    ser.write(EOT)
    ser.flush()
    return time.perf_counter() - start

def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")    # Windows 控制台默认 GBK，统一为 UTF-8

    path, baud, do_play_audio, video_files = load_config()
    port = choose_port()
    frames, meta = fanv.read_fanv(path)
    print(f"发送 {path} -> {port} @ {baud} bps，共 {len(frames)} 帧，{meta['fps']} fps")

    with serial.serial_for_url(port, baud, timeout=0) as ser:
        audio = None
        if do_play_audio:
            audio = start_audio(find_video(path, video_files))
        try:
            if audio is not None:
                time.sleep(AUDIO_START_DELAY)
            elapsed = send_frames(ser, frames, meta["led_num"], meta["divide_num"], meta["fps"])
        finally:
            stop_audio(audio)

    print(f"发送完成，耗时 {elapsed:.2f} s（理论 {len(frames) / meta['fps']:.2f} s）")

if __name__ == "__main__":
    main()
