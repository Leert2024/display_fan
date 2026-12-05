# 风扇全息显示屏 STM32工程
STM32F407ZGT6工程，基于CMake，使用HAL库。  

## 核心文件
- [common.c](Core\Src\common.c)：任务调度
- [fan.c](BUPT_RobotTeam_Libraries\hardware\fan\fan.c)：风扇显示屏主逻辑
- [pattern.c](BUPT_RobotTeam_Libraries\hardware\fan\pattern.c)：图片模式（`# define PIC_MODE`）时显示的图片
- [stream_lower.c](BUPT_RobotTeam_Libraries\hardware\fan\stream_lower.c)：视频模式（`# define VIDEO_MODE`）下串口视频流数据处理

## 模式
在[fan.c](BUPT_RobotTeam_Libraries\hardware\fan\fan.c)中选择模式（`# define VIDEO_MODE`或`# define PIC_MODE`）  
图片模式下，上电即可运行  
视频模式下，先上电，然后运行[send.py](../stream_upper/send.py)  
