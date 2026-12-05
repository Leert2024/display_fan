# 风扇全息显示屏
本工程基于STM32F407，实现了一种风扇全息显示屏。  
![效果展示](docs/demo.jpg)  
具体地，使用一根贴有数十个LED的直杆，直杆中心连一个电机；电机旋转时，LED会根据配置的图案快速切换。由于视觉暂留效应，用户可以观察到整个圆面上显示出完整的图案。  
支持上位机传输特定格式的视频信号，实现视频播放。相关内容见[风扇全息显示屏 视频转换](stream_upper/README.md)。  
配置显示图案的方式见[风扇全息显示屏图案生成](pattern_gen/README.md)。  

## 原理简介
大疆M2006电机编码器值范围为0~294911。  
将其分为`divide_num`份，每份对应一种LED灯带显示模式。  
在电机旋转时，根据当前编码器值，将LED灯带显示模式切换到对应的模式。  

## 目录
- mcu_project：STM32F407工程目录，基于CMake
- pattern_gen：生成想要展示的图案
- stream_upper：将视频转换为特定格式的视频信号，并通过串口发送给下位机
- docs：包含演示视频、相关器材的说明书

## 视频演示
【自制全息风扇显示屏播放知名艺人打篮球视频】 https://www.bilibili.com/video/BV1CiCwzBEx2/?share_source=copy_web&vd_source=c852bfa1447e5d2241759edd3f9f2181