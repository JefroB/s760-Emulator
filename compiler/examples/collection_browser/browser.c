#include <s760/console.h>
#include "browser.h"
static s760_media media;
static s760_scsi_browser browser;
static unsigned short rows[2000];
static unsigned phase,target,item,armed,error;
static s760_scsi_image_entry selected;
static char text[27],pending[8][27],shown[8][27];
static unsigned shown_valid;
static int stage(unsigned row,const char *s){
 unsigned n=0;while(s[n] && n<26){pending[row][n]=s[n];++n;}
 if(s[n])return S760_INVALID;
 while(n<27)pending[row][n++]=0;
 return S760_OK;
}
static int flush(void){
 for(unsigned row=0;row<8;++row){
  unsigned different=!shown_valid;
  for(unsigned i=0;i<27;++i)if(pending[row][i]!=shown[row][i])different=1;
  if(different){int e=s760_console_line(row,pending[row]);if(e)return e;
   for(unsigned i=0;i<27;++i)shown[row][i]=pending[row][i];}
 }
 shown_valid=1;return S760_OK;
}
unsigned collection_ui_phase(void){return phase;}
static void hex(unsigned long value,unsigned digits,char *p){
 const char *h="0123456789ABCDEF";
 while(digits){p[--digits]=h[value&15];value>>=4;}
}
static int draw(void){
 int e;
 for(unsigned i=0;i<8;++i)if((e=stage(i,"")))return e;
 if((e=stage(0,"S760 IMAGE COLLECTIONS")))return e;
 if((e=stage(1,target?(phase==3?"CD READ ONLY":"CD EXPECTED"):(phase==3?"HDD WRITABLE":"HDD EXPECTED"))))return e;
 const char *dir=s760_scsi_default_collections[target].directory;
 if((e=stage(2,dir)))return e;
 if(phase==0){
  if((e=stage(4,"SELECT COLLECTION")))return e;
 }else if(phase==4){
  text[0]='E';text[1]='R';text[2]='R';text[3]=' ';hex(error,4,text+4);text[8]=0;
  if((e=stage(4,text)))return e;
 }else if(!browser.count){if((e=stage(4,"EMPTY COLLECTION")))return e;}
 else {
  e=s760_scsi_browser_entry(&browser,item,&selected);if(e)return e;
  for(unsigned i=0;i<26;++i){unsigned c=selected.name[i];if(c>='a'&&c<='z')c-=32;text[i]=(c>='A'&&c<='Z')||(c>='0'&&c<='9')?c:' ';}text[26]=0;
  if((e=stage(3,text)))return e;
  hex(selected.index,2,text);text[2]=' ';hex(selected.size_high,2,text+3);hex(selected.size_low,8,text+5);text[13]=0;
  if((e=stage(4,text)))return e;
  if((e=stage(5,phase==2?"CONFIRM MOUNT":phase==3?"IMAGE MOUNTED":"INDEX AND BYTE SIZE HEX")))return e;
 }
 if((e=stage(6,"VALUE OR BALL TO MOVE")))return e;
 if((e=stage(7,"F1 SELECT F2 BACK")))return e;return flush();
}
int collection_ui_open(s760_media h){media=h;phase=target=item=armed=error=shown_valid=0;return draw();}
int collection_ui_step(int movement,unsigned buttons){
 unsigned click=armed && buttons; if(!buttons)armed=1;else armed=0;
 unsigned changed=0;
 if(movement && phase<2){unsigned n=phase?browser.count:6;
  unsigned *p=phase?&item:&target;if(n){*p=movement>0?(*p+1)%n:(*p?*p-1:n-1);changed=1;}}
 if(click && buttons==2){phase=phase==2||phase==3?1:0;changed=1;}
 else if(click && buttons==1){
  if(phase==0||phase==4){
   error=s760_scsi_browser_refresh(&browser,media,&s760_scsi_default_collections[target],rows,100,1000);
   item=0;phase=error?4:1;
  }else if(phase==1 && browser.count)phase=2;
  else if(phase==2){error=s760_scsi_browser_select(&browser,item,1000);phase=error?4:3;}
  changed=1;
 }
 return changed?draw():S760_OK;
}
