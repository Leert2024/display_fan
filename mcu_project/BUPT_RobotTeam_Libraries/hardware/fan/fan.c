# include "fan.h"
# include "main.h"
# include "pattern.h"
# include "stream_lower.h"
# include "hardware/ws2812/ws2812.h"
# include "MotorLib/M2006.h"
# include "SimpleLib/core/soft_timer.h"

# define VIDEO_MODE
// # define PIC_MODE

# define FAN_MOTOR_ID 2 // 风扇电机ID
# define MOTOR_MAX_SPEED 480.0
# define ACC_TIME 5000	// 加速用时
# define PATTERN_VEL 0.05	// 图片旋转速度(rpm)
# define SWITCH_PERIOD  4000	// 图片切换间隔
# define SWITCH_TIME    1000    // 图片切换耗时

uint32_t acc_start_tick = 0;	// 电机加速开始时间
static uint16_t offset = 0;
static uint32_t switch_start_tick = 0;	// 切换开始时刻
static uint8_t pattern_index = 0;	// 当前在播放哪一张图案
static uint8_t old_pattern_index = 0;	// 先前播放的图案

uint16_t pos_piece = 0;	// 当前位置片

# ifdef VIDEO_MODE
static const uint8_t blank_pattern[DIVIDE_NUM][LED_NUM][3];	// 无视频帧时用于清屏
# endif

/**
 * @brief	加1取模
 */
static inline unsigned int mod_inc(unsigned int num, unsigned int mod){
	return (num + 1) % mod;
}

/**
 * @brief	减1取模
 */
static inline unsigned int mod_dec(unsigned int num, unsigned int mod){
	return (num + mod - 1) % mod;
}

/**
 * @brief	获取图案的一个字节
 * @param	pattern 图案
 * @param	piece 切片
 * @param	led_index LED索引（0~LED_NUM-1）
 * @param	color_component 颜色（RGB）分量（0~2）
 */
static inline uint8_t get_byte_of_pattern(uint8_t* pattern, uint16_t piece, uint16_t led_index, uint8_t color_component){
    return pattern[(piece * LED_NUM + led_index) * 3 + color_component];
}

/**
 * @brief	图案旋转定时器中断
 */
static uint8_t rotate(uint16_t cycle_count){
    offset = PATTERN_VEL > 0 ? mod_inc(offset, DIVIDE_NUM) : mod_dec(offset, DIVIDE_NUM);
    return 0;
}

/**
 * @brief	图案切换定时器中断
 */
static uint8_t switch_pattern(uint16_t cycle_count){
	if(HAL_GetTick() - acc_start_tick < ACC_TIME)return 0;	// 加速阶段不切换
    switch_start_tick = HAL_GetTick();
	old_pattern_index = pattern_index;
	pattern_index = mod_inc(pattern_index, PATTERN_NUM);
    return 0;
}

void Fan_Init(void){
	M2006_Init(FAN_MOTOR_ID);
# ifdef VIDEO_MODE
	StreamLower_Init();
# endif
	if(PATTERN_VEL != 0){
		uint32_t rotate_period = (uint32_t)(60000.0 / (float)(PATTERN_VEL * DIVIDE_NUM));
		SoftTimer_Start(rotate_period, rotate);
	}
# ifdef PIC_MODE
	SoftTimer_Start(SWITCH_PERIOD, switch_pattern);
# endif
	acc_start_tick = HAL_GetTick();
}

/**
 * @brief	获取当前需要显示的图案
 * @return	当前需要显示的图案（数组首地址）
 */
static uint8_t* get_pattern(void){
# ifdef PIC_MODE
	/* 切换动画处理 */
	uint8_t display_pattern_index;
	if(pattern_index != old_pattern_index){
		uint16_t new_index;
		uint32_t switch_time = HAL_GetTick() - switch_start_tick;
		if(switch_time < SWITCH_TIME){
			new_index = (uint16_t)((float)switch_time * (DIVIDE_NUM / 2) / SWITCH_TIME);
		}else new_index = DIVIDE_NUM / 2;
		
		if(pos_piece < DIVIDE_NUM / 2){
			if(PATTERN_VEL < 0){
				display_pattern_index = pos_piece <= new_index ? pattern_index : old_pattern_index;
			}else{
				display_pattern_index = pos_piece >= DIVIDE_NUM / 2 - new_index - 1 ? pattern_index : old_pattern_index;
			}
		}else{
			if(PATTERN_VEL < 0){
				display_pattern_index = pos_piece <= new_index + DIVIDE_NUM / 2 ? pattern_index : old_pattern_index;
			}else{
				display_pattern_index = pos_piece >= DIVIDE_NUM - new_index - 1 ? pattern_index : old_pattern_index;
			}
		}
	}else{
		display_pattern_index = pattern_index;
	}
	return (uint8_t*)pattern[display_pattern_index];
# endif
# ifdef VIDEO_MODE
	uint8_t* video_pattern = StreamLower_GetPattern();
	return video_pattern ? video_pattern : (uint8_t*)blank_pattern;
# endif
}

/**
 * @brief	获取当前需要显示的切片
 * @return	当前需要显示的切片(0~DIVIDE_NUM-1)
 */
static uint16_t get_piece(void){
	uint16_t piece = (uint16_t)(pos_piece + offset) % DIVIDE_NUM;
	return piece;
}

/**
 * @brief	将特定图案的特定切片显示到灯带
 * @param	pattern 图案
 * @param	piece 切片
 */
static void display_to_WS2812(uint8_t* pattern, uint16_t piece){
	for(uint8_t i = 0; i < LED_NUM; i++){
        WS2812_SetSingle(
            LED_NUM - 1 - i, 
            get_byte_of_pattern(pattern, piece, i, 0), 
            get_byte_of_pattern(pattern, piece, i, 1), 
            get_byte_of_pattern(pattern, piece, i, 2)
        );
    }
    for(uint8_t i = 0; i < LED_NUM; i++){
        WS2812_SetSingle(
            19 + i, 
			get_byte_of_pattern(pattern, (piece + DIVIDE_NUM / 2) % DIVIDE_NUM, i, 0),
			get_byte_of_pattern(pattern, (piece + DIVIDE_NUM / 2) % DIVIDE_NUM, i, 1),
			get_byte_of_pattern(pattern, (piece + DIVIDE_NUM / 2) % DIVIDE_NUM, i, 2)
        );
    }
    WS2812_Refresh();
}

void Fan_Update(void){
	/* 电机加速（仅前ACC_TIME ms内有效） */
	static uint32_t last_tick = 0;
	if(HAL_GetTick() - acc_start_tick <= ACC_TIME){
		if(HAL_GetTick() - last_tick >= 10){
			last_tick = HAL_GetTick();
			M2006_SetVel(FAN_MOTOR_ID, (float)(HAL_GetTick() - acc_start_tick) * MOTOR_MAX_SPEED / (float)ACC_TIME);
		}
	}
	
	/* 灯带显示切换 */
    static uint16_t last_pos_piece = 0;
    uint32_t pos = M2006_GetPos(FAN_MOTOR_ID);
    pos_piece = pos / (294912 / DIVIDE_NUM);
    if(pos_piece == last_pos_piece)return;

	uint8_t* pattern = get_pattern();
	uint16_t piece = get_piece();
	display_to_WS2812(pattern, piece);
    
	last_pos_piece = pos_piece;
}
