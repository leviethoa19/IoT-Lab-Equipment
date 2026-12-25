/* ILI9341 init sequence adapted from STMicroelectronics stm32-ili9341,
 * Copyright (c) 2014 STMicroelectronics. License in vendor/LICENSE_LCD.md.
 * Pin mapping/timings follow STMicroelectronics 32f429idiscovery-bsp.
 * Application drawing and direct-register integration are project code.
 */
#include "board.h"
#include "lcd.h"
#include <string.h>
static uint16_t pixels[320][240] __attribute__((aligned(16)));
static int ready;
static void pin(GPIO_TypeDef *p,int n,int mode,int af){p->MODER=(p->MODER&~(3U<<(2*n)))|((uint32_t)mode<<(2*n));p->OSPEEDR|=3U<<(2*n);if(mode==2){p->AFR[n/8]=(p->AFR[n/8]&~(15U<<((n%8)*4)))|((uint32_t)af<<((n%8)*4));}}
static void lcd_byte(int data,uint8_t b){
 GPIOC->BSRR=1U<<18;GPIOD->BSRR=1U<<(data?13:29);
 while(!(SPI5->SR&SPI_SR_TXE)){}
 *(__IO uint8_t*)&SPI5->DR=b;
 while(!(SPI5->SR&SPI_SR_RXNE)){}
 (void)*(__IO uint8_t*)&SPI5->DR;
 while(SPI5->SR&SPI_SR_BSY){}
 GPIOC->BSRR=1U<<2;
}
static void fill(int x,int y,int w,int h,uint16_t color){for(int j=y;j<y+h&&j<320;j++)for(int i=x;i<x+w&&i<240;i++)if(i>=0&&j>=0)pixels[j][i]=color;}
/* Project-authored 5x7 uppercase glyphs, row bitmaps. */
static const char chars[]=" ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-.:/";
static const uint8_t glyphs[][7]={
{0,0,0,0,0,0,0},{14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},{30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},{14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},{7,2,2,2,18,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},{17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},{30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},{15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},{17,17,17,17,17,10,4},{17,17,17,21,21,21,10},{17,17,10,4,10,17,17},{17,17,10,4,4,4,4},{31,1,2,4,8,16,31},
{14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},{30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,16,30,1,1,30},{14,16,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},{14,17,17,15,1,1,14},{0,0,0,31,0,0,0},{0,0,0,0,0,12,12},{0,12,12,0,12,12,0},{1,2,2,4,8,8,16}};
static void text(int x,int y,const char *s,int scale,uint16_t color){
 for(;*s;s++,x+=6*scale){const char *p=strchr(chars,*s);unsigned idx=p?(unsigned)(p-chars):0;
  for(int j=0;j<7;j++)for(int i=0;i<5;i++)if(glyphs[idx][j]&(1U<<(4-i)))fill(x+i*scale,y+j*scale,scale,scale,color);
 }
}
static void center(int y,const char *s,int scale,uint16_t color){text((240-(int)strlen(s)*6*scale)/2,y,s,scale,color);}
void lcd_state(const char *state){
 if(!ready)return;
 fill(0,0,240,320,0xf7be);fill(0,0,240,75,0x128a);center(23,"LABLINK",4,0xffff);
 center(90,"STATION 01",2,0x4c73);fill(22,116,196,2,0xc6d7);
 const char *line="SCAN STUDENT";const char *hint="RFID + FACE";uint16_t color=0x128a;
 if(!strcmp(state,"VERIFY_FACE")){line="VERIFY FACE";hint="USE LAPTOP CAMERA";}
 else if(!strcmp(state,"WAIT_DEVICE")){line="SELECT DEVICE";hint="ON WEB OR SCAN TAG";}
 else if(!strcmp(state,"WAIT_SERVER")){line="PLEASE WAIT";hint="SERVER CONFIRMING";}
 else if(!strcmp(state,"SUCCESS")){line="SUCCESS";hint="TRANSACTION SAVED";}
 else if(!strcmp(state,"ERROR")){line="CHECK RESULT";hint="SEE LAPTOP SCREEN";color=0xc9e6;}
 else if(!strcmp(state,"CARD")){line="CARD READ";hint="UID SENT TO LAPTOP";}
 else if(!strcmp(state,"RETURN")){line="RETURN MODE";hint="SCAN STUDENT CARD";}
 else if(!strcmp(state,"OFFLINE")){line="OFFLINE";hint="CHECK CONNECTION";color=0xc9e6;}
 center(147,line,2,color);center(192,hint,1,0x4c73);fill(22,235,196,2,0xc6d7);center(264,"STM32F429I-DISC1",1,0x4c73);center(287,"IOT LAB EQUIPMENT",1,0x4c73);
}
void lcd_uid(const char *uid){if(!ready)return;lcd_state("CARD");center(216,uid,1,0x128a);}
void lcd_init(void){
 RCC->AHB1ENR|=RCC_AHB1ENR_GPIOBEN|RCC_AHB1ENR_GPIOCEN|RCC_AHB1ENR_GPIOFEN;
 (void)RCC->AHB1ENR;
 pin(GPIOC,1,1,0);GPIOC->BSRR=1U<<1; /* Keep onboard gyro deselected. */
 pin(GPIOC,2,1,0);GPIOC->BSRR=1U<<2;pin(GPIOD,13,1,0);GPIOD->BSRR=1U<<13;
 pin(GPIOF,7,2,5);pin(GPIOF,8,2,5);pin(GPIOF,9,2,5);
 RCC->APB2ENR|=RCC_APB2ENR_SPI5EN;SPI5->CR1=SPI_CR1_MSTR|SPI_CR1_SSM|SPI_CR1_SSI|(3U<<3)|SPI_CR1_SPE;
 lcd_byte(0,0xCA);
 lcd_byte(1,0xC3);
 lcd_byte(1,0x08);
 lcd_byte(1,0x50);
 lcd_byte(0,0xCF);
 lcd_byte(1,0x00);
 lcd_byte(1,0xC1);
 lcd_byte(1,0x30);
 lcd_byte(0,0xED);
 lcd_byte(1,0x64);
 lcd_byte(1,0x03);
 lcd_byte(1,0x12);
 lcd_byte(1,0x81);
 lcd_byte(0,0xE8);
 lcd_byte(1,0x85);
 lcd_byte(1,0x00);
 lcd_byte(1,0x78);
 lcd_byte(0,0xCB);
 lcd_byte(1,0x39);
 lcd_byte(1,0x2C);
 lcd_byte(1,0x00);
 lcd_byte(1,0x34);
 lcd_byte(1,0x02);
 lcd_byte(0,0xF7);
 lcd_byte(1,0x20);
 lcd_byte(0,0xEA);
 lcd_byte(1,0x00);
 lcd_byte(1,0x00);
 lcd_byte(0,0xB1);
 lcd_byte(1,0x00);
 lcd_byte(1,0x1B);
 lcd_byte(0,0xB6);
 lcd_byte(1,0x0A);
 lcd_byte(1,0xA2);
 lcd_byte(0,0xC0);
 lcd_byte(1,0x10);
 lcd_byte(0,0xC1);
 lcd_byte(1,0x10);
 lcd_byte(0,0xC5);
 lcd_byte(1,0x45);
 lcd_byte(1,0x15);
 lcd_byte(0,0xC7);
 lcd_byte(1,0x90);
 lcd_byte(0,0x36);
 lcd_byte(1,0xC8);
 lcd_byte(0,0xF2);
 lcd_byte(1,0x00);
 lcd_byte(0,0xB0);
 lcd_byte(1,0xC2);
 lcd_byte(0,0xB6);
 lcd_byte(1,0x0A);
 lcd_byte(1,0xA7);
 lcd_byte(1,0x27);
 lcd_byte(1,0x04);
 lcd_byte(0,0x2A);
 lcd_byte(1,0x00);
 lcd_byte(1,0x00);
 lcd_byte(1,0x00);
 lcd_byte(1,0xEF);
 lcd_byte(0,0x2B);
 lcd_byte(1,0x00);
 lcd_byte(1,0x00);
 lcd_byte(1,0x01);
 lcd_byte(1,0x3F);
 lcd_byte(0,0xF6);
 lcd_byte(1,0x01);
 lcd_byte(1,0x00);
 lcd_byte(1,0x06);
 lcd_byte(0,0x2C);
 delay_ms(200);
 lcd_byte(0,0x26);
 lcd_byte(1,0x01);
 lcd_byte(0,0xE0);
 lcd_byte(1,0x0F);
 lcd_byte(1,0x29);
 lcd_byte(1,0x24);
 lcd_byte(1,0x0C);
 lcd_byte(1,0x0E);
 lcd_byte(1,0x09);
 lcd_byte(1,0x4E);
 lcd_byte(1,0x78);
 lcd_byte(1,0x3C);
 lcd_byte(1,0x09);
 lcd_byte(1,0x13);
 lcd_byte(1,0x05);
 lcd_byte(1,0x17);
 lcd_byte(1,0x11);
 lcd_byte(1,0x00);
 lcd_byte(0,0xE1);
 lcd_byte(1,0x00);
 lcd_byte(1,0x16);
 lcd_byte(1,0x1B);
 lcd_byte(1,0x04);
 lcd_byte(1,0x11);
 lcd_byte(1,0x07);
 lcd_byte(1,0x31);
 lcd_byte(1,0x33);
 lcd_byte(1,0x42);
 lcd_byte(1,0x05);
 lcd_byte(1,0x0C);
 lcd_byte(1,0x0A);
 lcd_byte(1,0x28);
 lcd_byte(1,0x2F);
 lcd_byte(1,0x0F);
 lcd_byte(0,0x11);
 delay_ms(200);
 lcd_byte(0,0x29);
 lcd_byte(0,0x2C);
 const int a[]={3,4,6,11,12},b[]={8,9,10,11},c[]={6,7,10},dd[]={3,6},g[]={6,7,11};
 for(unsigned i=0;i<sizeof(a)/sizeof(a[0]);i++)pin(GPIOA,a[i],2,14);
 for(unsigned i=0;i<sizeof(b)/sizeof(b[0]);i++)pin(GPIOB,b[i],2,14);
 for(unsigned i=0;i<sizeof(c)/sizeof(c[0]);i++)pin(GPIOC,c[i],2,14);
 for(unsigned i=0;i<sizeof(dd)/sizeof(dd[0]);i++)pin(GPIOD,dd[i],2,14);
 for(unsigned i=0;i<sizeof(g)/sizeof(g[0]);i++)pin(GPIOG,g[i],2,14);
 pin(GPIOF,10,2,14);pin(GPIOB,0,2,9);pin(GPIOB,1,2,9);pin(GPIOG,10,2,9);pin(GPIOG,12,2,9);
 RCC->PLLCFGR=(RCC->PLLCFGR&~(RCC_PLLCFGR_PLLM|RCC_PLLCFGR_PLLSRC))|16U;
 RCC->PLLSAICFGR=(192U<<6)|(4U<<28);RCC->DCKCFGR=(RCC->DCKCFGR&~RCC_DCKCFGR_PLLSAIDIVR)|(2U<<16);
 RCC->CR|=RCC_CR_PLLSAION;uint32_t start=ticks;
 while(!(RCC->CR&RCC_CR_PLLSAIRDY))if(ticks-start>100)return;
 RCC->APB2ENR|=RCC_APB2ENR_LTDCEN;
 LTDC->SSCR=(9U<<16)|1;LTDC->BPCR=(29U<<16)|3;LTDC->AWCR=(269U<<16)|323;LTDC->TWCR=(279U<<16)|327;
 LTDC->GCR=0;LTDC->BCCR=0;
 LTDC_Layer1->WHPCR=(269U<<16)|30;LTDC_Layer1->WVPCR=(323U<<16)|4;
 LTDC_Layer1->PFCR=2;LTDC_Layer1->CACR=255;LTDC_Layer1->DCCR=0;LTDC_Layer1->BFCR=(4U<<8)|5;
 LTDC_Layer1->CFBAR=(uint32_t)pixels;LTDC_Layer1->CFBLR=(480U<<16)|483;LTDC_Layer1->CFBLNR=320;LTDC_Layer1->CR=1;
 ready=1;lcd_state("WAIT_STUDENT");LTDC->SRCR=1;LTDC->GCR|=1;
}
