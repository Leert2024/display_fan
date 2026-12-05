# ifndef __STREAM_LOWER_H__
# define __STREAM_LOWER_H__

# include <stdint.h>

# define STREAM_LOWER_UART_INDEX 3

void StreamLower_Init(void);
uint8_t* StreamLower_GetPattern(void);
void StreamLower_RecvCallback(uint8_t index, uint8_t* buf, uint32_t len);

# endif
