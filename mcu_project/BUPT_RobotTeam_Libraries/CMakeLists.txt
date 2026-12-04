# BUPT_RobotTeam_Libraries: 团队通用库与项目硬件驱动
# 头文件以本目录为根引用, 如 #include "hardware/fan/fan.h"

# MotorLib、SimpleLib 相对固定, 显式列出源文件
set(BUPT_MOTOR_LIB_SRC
    MotorLib/M2006.c
    MotorLib/crc_calc.c
    MotorLib/dji_boardv2_can.c
    MotorLib/dji_boardv2_uart.c
    MotorLib/xm430.c
)

set(BUPT_SIMPLE_LIB_SRC
    SimpleLib/simplelib.c
    SimpleLib/can/can_func.c
    SimpleLib/can/can_utils.c
    SimpleLib/cmd/cmd.c
    SimpleLib/cmd/cmd_func.c
    SimpleLib/core/soft_timer.c
    SimpleLib/utils/hash.c
    SimpleLib/utils/kalman.c
    SimpleLib/utils/utils.c
    SimpleLib/utils/vec.c
)

# hardware 内容随项目频繁变化, 自动收集源文件
file(GLOB_RECURSE BUPT_HARDWARE_SRC CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_SOURCE_DIR}/hardware/*.c
)

add_library(BUPT_RobotTeam_Libraries OBJECT
    ${BUPT_MOTOR_LIB_SRC}
    ${BUPT_SIMPLE_LIB_SRC}
    ${BUPT_HARDWARE_SRC}
)

# 对外暴露的头文件根目录为 BUPT_RobotTeam_Libraries 一级子目录
target_include_directories(BUPT_RobotTeam_Libraries PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}
)

# 依赖 Core/Inc 与 HAL 驱动
target_link_libraries(BUPT_RobotTeam_Libraries PUBLIC
    stm32cubemx
)
