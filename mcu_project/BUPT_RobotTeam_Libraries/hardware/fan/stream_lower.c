# include <stdint.h>
# include <string.h>
# include "stream_lower.h"
# include "serial.h"
# include "pattern.h"

# define STREAM_LOWER_BUF_NUM 3    // 帧缓冲数量：写入、就绪、显示各占一帧
# define STREAM_LOWER_PIECE_LEN (LED_NUM * 3)   // 单个切片的负载长度

# define STREAM_LOWER_PKT_TAIL   0x55   // 包尾字节
# define STREAM_LOWER_FRAME_TAIL 0xAA   // 帧尾字节
# define STREAM_LOWER_EOT        0x04   // 视频流结束字节

/* 串口消息解析状态 */
typedef enum{
    STREAM_LOWER_STATE_BODY,    // 接收切片负载
    STREAM_LOWER_STATE_TAIL,    // 负载已收满，等待包尾
}StreamLower_State_t;

static uint8_t stream_lower_buf[STREAM_LOWER_BUF_NUM][DIVIDE_NUM][LED_NUM][3];
static StreamLower_State_t state = STREAM_LOWER_STATE_BODY;
static uint8_t* body_ptr = 0;       // 当前切片负载的写入地址
static uint16_t body_count = 0;     // 当前切片已接收的负载字节数
static uint16_t piece_count = 0;    // 当前帧已接收的切片数
static uint8_t write_slot = 0;      // 生产者正在写入的帧
static uint8_t ready_slot = 0;      // 已写完待消费的帧
static uint8_t display_slot = 0;    // 消费者正在显示的帧
static uint8_t has_ready = 0;
static uint8_t has_display = 0;

/**
 * @brief   获取帧缓冲中某个切片的负载地址
 * @param   slot 帧缓冲下标
 * @param   piece 切片号
 * @return  该切片负载的首地址
 */
static uint8_t* get_piece_addr(uint8_t slot, uint16_t piece){
    return (uint8_t*)stream_lower_buf[slot] + piece * STREAM_LOWER_PIECE_LEN;
}

/**
 * @brief   用0x00补齐当前切片中未收到的负载
 */
static void pad_piece(void){
    memset(body_ptr + body_count, 0, STREAM_LOWER_PIECE_LEN - body_count);
}

/**
 * @brief   开始接收新切片
 */
static void start_piece(void){
    body_ptr = get_piece_addr(write_slot, piece_count);
    body_count = 0;
    state = STREAM_LOWER_STATE_BODY;
}

/**
 * @brief   完成当前帧，将其交给消费者显示
 * @note    缓冲满时用新帧覆盖尚未消费的就绪帧，保证生产者始终有帧可写
 */
static void finish_frame(void){
    uint8_t free_slot = 0;

    if(has_ready){
        free_slot = ready_slot;     // 旧的就绪帧被新帧取代
    }else{
        for(uint8_t i = 0; i < STREAM_LOWER_BUF_NUM; i++){
            if(i == write_slot)continue;
            if(has_display && i == display_slot)continue;
            free_slot = i;
            break;
        }
    }

    ready_slot = write_slot;
    has_ready = 1;
    write_slot = free_slot;
}

/**
 * @brief   完成当前切片，并开始接收下一个切片
 * @note    切片数达到一帧的量时直接提交该帧，不等待帧尾
 */
static void finish_piece(void){
    if(body_count < STREAM_LOWER_PIECE_LEN)pad_piece();
    body_count = 0;
    piece_count++;
    if(piece_count >= DIVIDE_NUM){
        piece_count = 0;
        finish_frame();
    }
    start_piece();
}

/**
 * @brief   结束当前帧并开始接收新帧
 * @note    未收齐的切片补0x00；一个切片都没收到时视为重复帧尾，忽略
 */
static void finish_frame_and_start(void){
    if(body_count > 0){
        pad_piece();
        body_count = 0;
        piece_count++;
    }
    if(piece_count == 0)return;     // 重复的帧尾，忽略

    for(uint16_t i = piece_count; i < DIVIDE_NUM; i++){
        memset(get_piece_addr(write_slot, i), 0, STREAM_LOWER_PIECE_LEN);
    }
    piece_count = 0;
    finish_frame();
    start_piece();
}

/**
 * @brief   复位视频流状态并清屏
 */
static void reset_stream(void){
    write_slot = 0;
    has_ready = 0;
    has_display = 0;
    piece_count = 0;
    start_piece();
}

/**
 * @brief   逐字节解析串口消息
 * @param   byte 收到的字节
 * @note    负载中的 0x55、0xAA、0x04 已由上位机替换，可安全用作控制字符；
 *          包尾、帧尾各连续发送两次，收到一次即生效，连续收到的第二次忽略
 */
static void feed_byte(uint8_t byte){
    switch(state){
    case STREAM_LOWER_STATE_BODY:
        if(byte == STREAM_LOWER_PKT_TAIL){
            if(body_count > 0)finish_piece();   // 空包视为连续包尾的第二个，忽略
        }else if(byte == STREAM_LOWER_FRAME_TAIL){
            finish_frame_and_start();
        }else if(byte == STREAM_LOWER_EOT){
            reset_stream();
        }else{
            body_ptr[body_count++] = byte;
            if(body_count >= STREAM_LOWER_PIECE_LEN)state = STREAM_LOWER_STATE_TAIL;
        }
        break;

    case STREAM_LOWER_STATE_TAIL:
        /* 负载已收满，根据后续字节判断包尾是否丢失 */
        if(byte == STREAM_LOWER_PKT_TAIL){
            finish_piece();
        }else if(byte == STREAM_LOWER_FRAME_TAIL){
            finish_frame_and_start();
        }else if(byte == STREAM_LOWER_EOT){
            reset_stream();
        }else{
            finish_piece();                 // 包尾丢失，当前包按已收满处理
            body_ptr[body_count++] = byte;  // 此字节属于下一个包
            state = STREAM_LOWER_STATE_BODY;
        }
        break;
    }
}

void StreamLower_Init(void){
    reset_stream();
    Serial_Start(STREAM_LOWER_UART_INDEX);
}

/**
 * @brief   获取当前需要显示的视频帧
 * @return  当前帧首地址；无视频帧时返回NULL
 * @note    每次调用都会消费最新的就绪帧
 */
uint8_t* StreamLower_GetPattern(void){
    if(has_ready){
        display_slot = ready_slot;
        has_display = 1;
        has_ready = 0;
    }
    return has_display ? (uint8_t*)stream_lower_buf[display_slot] : 0;
}

void StreamLower_RecvCallback(uint8_t index, uint8_t* buf, uint32_t len){
    if(index != STREAM_LOWER_UART_INDEX)return;
    for(uint32_t i = 0; i < len; i++){
        feed_byte(buf[i]);
    }
}
