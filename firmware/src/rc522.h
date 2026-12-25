#pragma once
#include <stdint.h>
uint8_t rc522_init(void);
/* Reads UID only. No protected card memory or authentication operations. */
int rc522_uid(uint8_t uid[10],uint8_t *length);

void rc522_debug(uint8_t out[6]);
