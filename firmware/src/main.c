#include "board.h"
#include "rc522.h"
#include "lcd.h"
#include <stdio.h>
#include <string.h>
static void command(const char *s) {
 if(!strcmp(s,"DIAG")){uint8_t d[6];char b[180];rc522_debug(d);snprintf(b,sizeof b,"{\"type\":\"reader\",\"version\":%u,\"tx\":%u,\"error\":%u,\"irq\":%u,\"framing\":%u,\"control\":%u,\"ticks\":%lu}\n",d[0],d[1],d[2],d[3],d[4],d[5],(unsigned long)ticks);serial_send(b);}
 else if(!strncmp(s,"DISPLAY ",8)){lcd_state(s+8);serial_send("{\"type\":\"ack\",\"command\":\"DISPLAY\"}\n");}
 else if(!strcmp(s,"PING")) serial_send("{\"type\":\"pong\"}\n");
 else if(!strcmp(s,"OK")) {led_result(1);serial_send("{\"type\":\"ack\",\"command\":\"OK\"}\n");}
 else if(!strcmp(s,"ERROR")) {led_result(0);serial_send("{\"type\":\"ack\",\"command\":\"ERROR\"}\n");}
 else serial_send("{\"type\":\"error\",\"code\":\"UNKNOWN_COMMAND\"}\n");
}
int main(void) {
 board_init();serial_send("{\"type\":\"hello\",\"board\":\"STM32F429I-DISC1\",\"protocol\":1}\n");
 lcd_init();
 uint8_t version=rc522_init();char line[120];
 snprintf(line,sizeof line,"{\"type\":\"reader\",\"version\":%u,\"connected\":%s}\n",version,(version&&version!=255)?"true":"false");serial_send(line);
 if(!version||version==255)led_result(0);
 uint32_t poll=ticks,last_seen=ticks,button_changed=ticks;int present=0,mode=0,button_last=0,button_stable=0;
 char input[32];unsigned used=0;int overflow=0;
 for(;;) {
  int ch=serial_get();
  if(ch==-2) {used=0;overflow=1;}
  else if(ch>=0) {
   if(ch=='\n') {if(!overflow){input[used]=0;command(input);}else serial_send("{\"type\":\"error\",\"code\":\"LINE_OVERFLOW\"}\n");used=0;overflow=0;}
   else if(ch!='\r') {if(used<sizeof(input)-1&&!overflow)input[used++]=(char)ch;else overflow=1;}
  }
  led_update();
  int button=(GPIOA->IDR&1)!=0;
  if(button!=button_last){button_changed=ticks;button_last=button;}
  if(button!=button_stable&&ticks-button_changed>=40){button_stable=button;if(button){mode=!mode;lcd_state(mode?"RETURN":"WAIT_STUDENT");serial_send(mode?"{\"type\":\"mode\",\"action\":\"RETURN\"}\n":"{\"type\":\"mode\",\"action\":\"BORROW\"}\n");}}
  if(ticks-poll>=150) {
   poll=ticks;uint8_t uid[10],len;
   if(version&&version!=255&&rc522_uid(uid,&len)) {
    last_seen=ticks;
    if(!present) {
     led_result(1); /* Local UID read feedback, independent of laptop. */
     char hex[21];static const char digits[]="0123456789ABCDEF";
     for(unsigned i=0;i<len;i++){hex[i*2]=digits[uid[i]>>4];hex[i*2+1]=digits[uid[i]&15];}hex[len*2]=0;lcd_uid(hex);
     snprintf(line,sizeof line,"{\"type\":\"card\",\"uid\":\"%s\",\"action\":\"%s\"}\n",hex,mode?"RETURN":"BORROW");serial_send(line);present=1;
    }
   } else if(ticks-last_seen>600) present=0;
  }
 }
}
