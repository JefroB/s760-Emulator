#ifndef S760_DIAGNOSTIC_AUDIO_METRICS_H
#define S760_DIAGNOSTIC_AUDIO_METRICS_H
#include <stdint.h>
/* Ignore small recrossings near zero. Wide arithmetic covers full int16 PCM. */
static unsigned diag_hysteretic_crossings(const int16_t *v,unsigned count){
 if(!count)return 0;
 int lo=32767,hi=-32768;
 for(unsigned i=0;i<count;++i){if(v[i]<lo)lo=v[i];if(v[i]>hi)hi=v[i];}
 long middle=(long)lo+((long)hi-lo)/2,band=((long)hi-lo)/8;
 int state=-1;unsigned crossings=0;
 for(unsigned i=0;i<count;++i){
  int next=v[i]>middle+band?1:v[i]<middle-band?0:state;
  if(state>=0&&next!=state)++crossings;state=next;
 }
 return crossings;
}
#endif
