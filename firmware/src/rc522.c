#include "board.h"
#include "rc522.h"
enum { COMMAND=1, COMMIRQ=4, DIVIRQ=5, ERROR=6, FIFO=9, FIFOLEVEL=10,
 CONTROL=12, FRAMING=13, MODE=17, TXMODE=18, RXMODE=19, TXCONTROL=20,
 TXASK=21, CRC_H=33, CRC_L=34, MODWIDTH=36, RFCFG=38,
 TMODE=42, TPRESCALER=43, TRELOAD_H=44, TRELOAD_L=45, VERSION=55 };
static void wr(uint8_t r,uint8_t v) {
 reader_select(1);spi_transfer((r<<1)&0x7e);spi_transfer(v);reader_select(0);
}
static uint8_t rd(uint8_t r) {
 reader_select(1);spi_transfer(0x80|((r<<1)&0x7e));uint8_t v=spi_transfer(0);reader_select(0);return v;
}
static int crc(const uint8_t *data,uint8_t n,uint8_t out[2]) {
 wr(COMMAND,0);wr(DIVIRQ,4);wr(FIFOLEVEL,0x80);
 for(uint8_t i=0;i<n;i++) wr(FIFO,data[i]);
 wr(COMMAND,3);uint32_t t=ticks;
 while(!(rd(DIVIRQ)&4)) if(ticks-t>30) {wr(COMMAND,0);return 0;}
 wr(COMMAND,0);out[0]=rd(CRC_L);out[1]=rd(CRC_H);return 1;
}
static int exchange(const uint8_t *tx,uint8_t count,uint8_t bits,uint8_t *rx,uint8_t capacity,uint8_t *n,uint8_t *last) {
 wr(COMMAND,0);wr(COMMIRQ,0x7f);wr(FIFOLEVEL,0x80);
 for(uint8_t i=0;i<count;i++) wr(FIFO,tx[i]);
 wr(FRAMING,bits);wr(COMMAND,0x0c);wr(FRAMING,bits|0x80);
 uint32_t t=ticks;uint8_t irq;
 do {irq=rd(COMMIRQ);if((irq&1)||ticks-t>40) {wr(COMMAND,0);return 0;}} while(!(irq&0x30));
 wr(FRAMING,bits);
 if(rd(ERROR)&0x1b) return 0; /* overflow, collision, parity, protocol */
 *n=rd(FIFOLEVEL);*last=rd(CONTROL)&7;
 if(*n==0||*n>capacity) return 0;
 for(uint8_t i=0;i<*n;i++) rx[i]=rd(FIFO);
 return 1;
}
uint8_t rc522_init(void) {
 reader_reset(0);delay_ms(2);reader_reset(1);delay_ms(50);
 wr(COMMAND,0x0f);delay_ms(50);
 uint8_t v=rd(VERSION);
 if(v==0||v==0xff) return v;
 wr(TXMODE,0);wr(RXMODE,0);wr(MODWIDTH,0x26);
 wr(TMODE,0x80);wr(TPRESCALER,0xa9);wr(TRELOAD_H,0x03);wr(TRELOAD_L,0xe8);
 wr(TXASK,0x40);wr(MODE,0x3d);wr(RFCFG,0x40);
 wr(TXCONTROL,rd(TXCONTROL)|3);return v;
}
int rc522_uid(uint8_t uid[10],uint8_t *length) {
 uint8_t tx[9]={0x52},rx[10],n,last;*length=0;
 /* WUPA permits presence checks even for an already selected card. */
 if(!exchange(tx,1,7,rx,10,&n,&last)||n!=2||last) return 0;
 static const uint8_t levels[]={0x93,0x95,0x97};
 for(uint8_t level=0;level<3;level++) {
  tx[0]=levels[level];tx[1]=0x20;
  if(!exchange(tx,2,0,rx,10,&n,&last)||n!=5||last) return 0;
  if((uint8_t)(rx[0]^rx[1]^rx[2]^rx[3])!=rx[4]) return 0;
  uint8_t cascade=rx[0]==0x88;
  for(uint8_t i=cascade?1:0;i<4;i++) {if(*length>=10)return 0;uid[(*length)++]=rx[i];}
  tx[0]=levels[level];tx[1]=0x70;
  for(uint8_t i=0;i<5;i++) tx[i+2]=rx[i];
  if(!crc(tx,7,tx+7)||!exchange(tx,9,0,rx,10,&n,&last)||n!=3||last) return 0;
  uint8_t check[2];if(!crc(rx,1,check)||check[0]!=rx[1]||check[1]!=rx[2]) return 0;
  if(!(rx[0]&4)) {
   if(cascade||!(*length==4||*length==7||*length==10)) return 0;
   /* Return card to HALT so the next WUPA is a defined presence check. */
   tx[0]=0x50;tx[1]=0;
   if(!crc(tx,2,tx+2)) return 0;
   (void)exchange(tx,4,0,rx,10,&n,&last); /* HALT intentionally has no response. */
   return 1;
  }
  if(!cascade||level==2) return 0;
 }
 return 0;
}

void rc522_debug(uint8_t out[6]){out[0]=rd(VERSION);out[1]=rd(TXCONTROL);out[2]=rd(ERROR);out[3]=rd(COMMIRQ);out[4]=rd(FRAMING);out[5]=rd(CONTROL);}
