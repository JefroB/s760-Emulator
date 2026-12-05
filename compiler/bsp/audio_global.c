/* Project-authored scalar startup, expressed as configuration loops.
 * Register/ordering facts: OS001F:5150/523C/52B6 and the identified cold-boot
 * bus trace. This contains no mixer program, coefficient resource or ROM reads.
 * Thirty-two reset slots are a hardware programming bound, not polyphony.
 */
void __s760_bsp_write16(unsigned,unsigned);
void __s760_board_filter_reset(void){
 __s760_bsp_write16(0xd014,23);
 __s760_bsp_write16(0xd010,0);__s760_bsp_write16(0xd012,0);
 __s760_bsp_write16(0xd016,0);__s760_bsp_write16(0xd018,25);
 for(unsigned slot=0;slot<32;++slot){
  __s760_bsp_write16(0xd040,slot);
  __s760_bsp_write16(0xd00a,0x200);__s760_bsp_write16(0xd008,0);
  __s760_bsp_write16(0xd022,0);__s760_bsp_write16(0xd020,0);
  __s760_bsp_write16(0xd02a,0);__s760_bsp_write16(0xd028,0);
  __s760_bsp_write16(0xd02e,0);__s760_bsp_write16(0xd02c,0);
  __s760_bsp_write16(0xd026,0);__s760_bsp_write16(0xd024,0);
  __s760_bsp_write16(0xd032,0);__s760_bsp_write16(0xd030,0);
  __s760_bsp_write16(0xd036,0);__s760_bsp_write16(0xd034,0x7fff);
  __s760_bsp_write16(0xd002,0);__s760_bsp_write16(0xd000,0);
  __s760_bsp_write16(0xd00e,0);__s760_bsp_write16(0xd00c,0);
  __s760_bsp_write16(0xd006,0);__s760_bsp_write16(0xd004,0);
 }
 __s760_bsp_write16(0xd010,0);__s760_bsp_write16(0xd012,0);
}
void __s760_board_output_reset(void){
 __s760_bsp_write16(0xd800,4);__s760_bsp_write16(0xd804,0x206);
 for(unsigned channel=0;channel<24;++channel){
  __s760_bsp_write16(0xd840+channel*2,0xfff0);
  __s760_bsp_write16(0xd806,0xfff0);
 }
 __s760_bsp_write16(0xd800,0x104);
}
void __s760_board_filter_release(void){
 __s760_bsp_write16(0xd012,0);__s760_bsp_write16(0xd010,0);
}
