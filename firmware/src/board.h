#pragma once
#include "stm32f429xx.h"
#include <stdint.h>
extern volatile uint32_t ticks;
void delay_ms(uint32_t ms);
void board_init(void);
void serial_send(const char *s);
int serial_get(void);
void led_result(int ok);
void led_update(void);
uint8_t spi_transfer(uint8_t b);
void reader_select(int active);
void reader_reset(int high);
