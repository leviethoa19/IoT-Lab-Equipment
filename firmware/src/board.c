#include "board.h"
volatile uint32_t ticks;
static uint32_t led_started,led_duration;
static int led_active;
uint32_t SystemCoreClock=16000000U;
static volatile uint8_t rx_buffer[128],rx_head,rx_tail,rx_error;
void USART1_IRQHandler(void) {
 uint32_t sr=USART1->SR;
 if(sr&(USART_SR_RXNE|USART_SR_ORE|USART_SR_FE|USART_SR_NE)) {
  uint8_t b=(uint8_t)USART1->DR;
  if(sr&(USART_SR_ORE|USART_SR_FE|USART_SR_NE)) {rx_error=1;return;}
  uint8_t next=(rx_head+1U)&127U;
  if(next==rx_tail)rx_error=1;
  else {rx_buffer[rx_head]=b;rx_head=next;}
 }
}
void SysTick_Handler(void) { ticks++; }
void delay_ms(uint32_t ms) { uint32_t t=ticks; while((uint32_t)(ticks-t)<ms) {} }
static void mode(GPIO_TypeDef *p,unsigned pin,unsigned value) {
 p->MODER=(p->MODER & ~(3U<<(pin*2)))|(value<<(pin*2));
}
static void af(GPIO_TypeDef *p,unsigned pin,unsigned value) {
 unsigned i=pin/8,shift=(pin%8)*4;
 p->AFR[i]=(p->AFR[i]&~(15U<<shift))|(value<<shift);mode(p,pin,2);
}
void board_init(void) {
 /* Reset clock is HSI 16 MHz, no PLL or external oscillator. */
 RCC->AHB1ENR |= RCC_AHB1ENR_GPIOAEN|RCC_AHB1ENR_GPIOEEN|RCC_AHB1ENR_GPIODEN|RCC_AHB1ENR_GPIOGEN;
 (void)RCC->AHB1ENR;
 mode(GPIOG,13,1);mode(GPIOG,14,1);mode(GPIOA,0,0);
 mode(GPIOE,4,1);GPIOE->BSRR=1U<<4;
 mode(GPIOD,2,1);GPIOD->BSRR=1U<<2;
 af(GPIOE,2,5);af(GPIOE,5,5);af(GPIOE,6,5);
 af(GPIOA,9,7);af(GPIOA,10,7);
 GPIOA->PUPDR=(GPIOA->PUPDR&~(3U<<20))|(1U<<20);
 RCC->APB2ENR|=RCC_APB2ENR_USART1EN|RCC_APB2ENR_SPI4EN;
 SPI4->CR1=SPI_CR1_MSTR|SPI_CR1_SSM|SPI_CR1_SSI|(4U<<3); /* Mode0, 16MHz/32=500kHz */
 SPI4->CR1|=SPI_CR1_SPE;
 USART1->BRR=139; /* HSI 16MHz / 115200, oversampling 16 */
 USART1->CR1=USART_CR1_UE|USART_CR1_TE|USART_CR1_RE|USART_CR1_RXNEIE;
 NVIC_EnableIRQ(USART1_IRQn);
 SysTick_Config(16000000U/1000U);
}
void serial_send(const char *s) {
 while(*s) { while(!(USART1->SR&USART_SR_TXE)) {} USART1->DR=(uint8_t)*s++; }
}
int serial_get(void) {
 if(rx_error){__disable_irq();rx_tail=rx_head;rx_error=0;__enable_irq();return -2;}
 if(rx_tail==rx_head)return -1;
 uint8_t b=rx_buffer[rx_tail];rx_tail=(rx_tail+1U)&127U;return b;
}
void led_update(void) {
 if(led_active && (uint32_t)(ticks-led_started)>=led_duration) {
  GPIOG->BSRR=(1U<<29)|(1U<<30);led_active=0;
 }
}
void led_result(int ok) {
 GPIOG->BSRR=(1U<<(13+16))|(1U<<(14+16));
 GPIOG->BSRR=1U<<(ok?13:14);
 led_started=ticks;led_duration=ok?700U:1200U;led_active=1;
}
uint8_t spi_transfer(uint8_t b) {
 uint32_t start=ticks;
 while(!(SPI4->SR&SPI_SR_TXE)) if(ticks-start>10) return 0;
 *(__IO uint8_t *)&SPI4->DR=b;
 while(!(SPI4->SR&SPI_SR_RXNE)) if(ticks-start>10) return 0;
 return *(__IO uint8_t *)&SPI4->DR;
}
void reader_select(int active) {
 if(!active){uint32_t t=ticks;while(SPI4->SR&SPI_SR_BSY)if(ticks-t>10)break;}
 GPIOE->BSRR=1U<<(active?20:4);
}
void reader_reset(int high) { GPIOD->BSRR=1U<<(high?2:18); }
