// license:BSD-3-Clause
// Experimental pipeline candidate. Not IC30 precision/electrical emulation.
#pragma once
#include <array>
#include <cstdint>
#include <cmath>

struct s760_mixer_candidate
{
 std::array<std::uint32_t,200> program{};
 std::array<std::uint16_t,200> coefficient{};
 std::array<double,128> ram{};
 // operand,A,B,read latch,add latch,two-slot pending pipeline
 std::array<double,7> state{};
 bool valid=false;

 void commit(unsigned selector,std::uint32_t word)
 {
  if(selector<200) program[selector]=word;
  else if(selector>=0x200 && selector<0x2c8) coefficient[selector-0x200]=std::uint16_t(word);
  else if(selector>=0x400 && selector<0x480) ram[selector-0x400]=std::int32_t(word);
 }
 std::array<double,2> frame(const std::array<double,24> &voices)
 {
  unsigned strobes=0;
  for(unsigned s=0;s<192;++s) {
   strobes+=(program[s]&2)!=0;
   if(coefficient[s]&0x4000) { valid=false;return {}; }
  }
  if(strobes!=24) { valid=false;return {}; }
  valid=true;
  // Canonical consumer windows, derived with phase and label delay together.
  // ISO2 physically exercises channels 1/13 at 44.1 kHz; other identities
  // retain conditional model coverage. This does not assert electrical phase.
  unsigned voice=0;double held=voices[19];std::array<double,2> out{};
  for(unsigned s=0;s<192;++s) {
   const auto w=program[s];const unsigned lo=w&65535,rd=(w>>16)&255,wr=w>>24;
   if(lo&2)held=voices[(voice++ + 20)%24];
   const double read=rd<128?ram[rd]:0,old_a=state[1];
   if((lo&1) && rd<128)state[4]=read;
   int mantissa=coefficient[s]&4095;if(mantissa&2048)mantissa-=4096;
   static constexpr unsigned shifts[4]={0,1,2,4};
   const double gain=std::ldexp(mantissa/2048.0,shifts[(coefficient[s]>>12)&3]);
   const double adds[4]={state[4],state[2],old_a,0};
   const double result=state[0]*gain+adds[(lo>>5)&3];
   if(!(lo&1) && rd<128)state[3]=read;
   const double operands[4]={held,state[3],state[2],old_a};
   state[0]=operands[(lo>>2)&3];
   // Playback-only audition: external serial input is explicitly silent.
   if(lo&16)state[0]=0;
   if(lo&256)state[2]=old_a;
   state[1]=result;const double delayed=state[5];state[5]=state[6];state[6]=result;
   if(wr<128)ram[wr]=delayed;
   if(s==190)out[0]=delayed;
   if(s==95)out[1]=delayed;
  }
  return out;
 }
};
