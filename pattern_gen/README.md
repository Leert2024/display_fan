# 风扇全息显示屏图案生成

## 使用方法
1. 在根目录下新建`config.json`，例：
    ```json
    {
        "led_num": 20,
        "divide_num": 144,
        "pattern_files": [
            "pics/wo.png",
            "pics/ai.png",
            "pics/bei.png",
            "pics/you.png"
        ],
        "do_save_to_mcu_project": true
    }
    ```
    其中：
    - `led_num`为一条半径（含圆心）上的LED数量；
    - `divide_num`表示将整个圆分成多少份；
    - `pattern_files`则是要生成的图案文件路径列表。图案切换顺序与`pattern_files`中的顺序一致；
    - `do_save_to_mcu_project`指示是否将生成的图案载入MCU工程中的.c文件、.h文件。
2. 绘制想显示的图片：复制`pics/template.png`，在图中的黑色圆形区域绘制想显示的图片。
3. 运行main.py，自动将图片及相关信息转换成[C语言数组](../mcu_project/Core/BUPT_RobotTeam_Libraries/hardware/fan/pattern.c)和[头文件](../mcu_project/Core/BUPT_RobotTeam_Libraries/hardware/fan/pattern.h)的内容。