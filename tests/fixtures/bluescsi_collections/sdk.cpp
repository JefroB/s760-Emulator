// Actual Toolbox dispatcher/switcher and SDK C; only bus, standard SCSI and
// filesystem hardware are substituted. This is not native or board execution.
#include "env.hpp"
#include "upstream_functions.inc"
#include "BlueSCSI_Toolbox.cpp"
#include <cassert>
typedef uint16_t s760_media;
typedef uint16_t s760_scsi_mount;
enum {S760_OK=0,S760_INVALID=1,S760_UNSUPPORTED=2,S760_BUSY=3,S760_BAD_HANDLE=4,S760_CONTEXT=5,S760_TIMEOUT=7,S760_NOT_READY=8,S760_CAPACITY=9,S760_IO=10,S760_READ_ONLY=12,S760_SHORT=13};
static unsigned held,commands,readiness_checks;
static unsigned __s760_scsi_status,__s760_scsi_message;
static int memory(const void *p,unsigned n){return p && !((uintptr_t)p&1) && n<=4000;}
static int enter(s760_media h){if(h!=9)return S760_BAD_HANDLE;if(held)return S760_BUSY;held=1;return 0;}
static int leave(int e){assert(held);held=0;return e;}
/* @@STATE@@ */
static int scsi_command_locked(s760_media,unsigned write,unsigned target,const unsigned char *cdb,unsigned n,void *out,unsigned bytes,unsigned){
 assert(held && !write && target>=1 && target<=6);++commands;
 auto &img=images[target];auto &t=scsiDev.targets[target];
 memset(scsiDev.cdb,0,16);memcpy(scsiDev.cdb,cdb,n);scsiDev.target=&t;
 scsiDev.status=0;scsiDev.phase=STATUS;scsiDev.dataLen=0;
 memset(scsiDev.data,0,sizeof(scsiDev.data));
 if(cdb[0]>=0xd7 && cdb[0]<=0xda){assert(scsiToolboxCommand()==1);}
 else if(cdb[0]==0){
  ++readiness_checks;
  // Emulate the standard ready response to the REAL switcher's eject flag.
  if(img.ejected){scsiDev.status=2;t.sense.code=2;t.sense.asc=0x3a00;
   img.ejected=false;img.reinsert_after_eject=false;}
  else if(!img.file.isOpen()){scsiDev.status=2;t.sense.code=2;t.sense.asc=0x0402;}
 }else if(cdb[0]==3){scsiDev.dataLen=18;scsiDev.data[0]=0x70;scsiDev.data[2]=t.sense.code;
  scsiDev.data[7]=10;scsiDev.data[12]=t.sense.asc>>8;scsiDev.data[13]=t.sense.asc;
 }else if(cdb[0]==0x12){scsiDev.dataLen=36;scsiDev.data[0]=img.deviceType==S2S_CFG_OPTICAL?5:0;
 }else if(cdb[0]==0x25){
  scsiDev.dataLen=8;uint32_t size=settings[target].blockSize,last=uint32_t(img.file.size()/size)-1;
  for(int i=0;i<4;i++){scsiDev.data[i]=last>>(24-i*8);scsiDev.data[4+i]=size>>(24-i*8);}
 }else if(cdb[0]==0x28){
  uint32_t lba=(uint32_t(cdb[2])<<24)|(uint32_t(cdb[3])<<16)|(uint32_t(cdb[4])<<8)|cdb[5];
  img.file.seekSet(uint64_t(lba)*settings[target].blockSize);
  scsiDev.dataLen=img.file.read(scsiDev.data,bytes);
 }else assert(false);
 __s760_scsi_status=scsiDev.status;__s760_scsi_message=0;
 if(scsiDev.status)return S760_IO;
 if(scsiDev.dataLen!=bytes)return S760_SHORT;
 if(bytes)memcpy(out,scsiDev.data,bytes);return 0;
}
static int scsi_command(s760_media h,unsigned w,unsigned t,const unsigned char *c,unsigned n,void *p,unsigned b,unsigned ticks){
 int e=enter(h);if(e)return e;e=scsi_command_locked(h,w,t,c,n,p,b,ticks);return leave(e);
}
/* @@SDK@@ */
static void fixture(std::string name,unsigned char value){std::ofstream f(sdroot/name,std::ios::binary);f<<std::string(8192,char(value));}
int main(int argc,char **argv){
 assert(argc==2);sdroot=fs::absolute(argv[1]);fs::create_directories(sdroot);use_dirs=true;
 uint16_t rows[2000],data[1024];unsigned count;
 assert(s760_scsi_collections_map_validate(s760_scsi_default_collections,6)==0);
 s760_scsi_collection custom[6];memcpy(custom,s760_scsi_default_collections,sizeof(custom));
 custom[0].target=0;memcpy(custom[0].directory,"HD00",5);
 assert(s760_scsi_collections_map_validate(custom,6)==0);
 custom[0].target=2;memcpy(custom[0].directory,"HD20",5);
 assert(s760_scsi_collections_map_validate(custom,6)==S760_INVALID); // duplicate
 custom[0].target=7;memcpy(custom[0].directory,"HD70",5);
 assert(s760_scsi_collections_map_validate(custom,6)==S760_INVALID); // initiator collision
 memcpy(custom,s760_scsi_default_collections,sizeof(custom));custom[0].directory[0]='C';
 assert(s760_scsi_collections_map_validate(custom,6)==S760_INVALID); // wrong class
 memcpy(custom,s760_scsi_default_collections,sizeof(custom));custom[0].directory[4]='X';
 assert(s760_scsi_collections_map_validate(custom,6)==S760_INVALID); // unterminated
 assert(s760_scsi_collections_map_validate(custom,0)==S760_INVALID);
 assert(s760_scsi_collections_map_validate(custom,8)==S760_INVALID);
 assert(s760_scsi_collections_map_validate(nullptr,6)==S760_INVALID);
 for(unsigned id=1;id<=6;++id){
  const auto &entry=s760_scsi_default_collections[id-1];assert(entry.target==id && entry.kind==(id==1?0:5));
  images[id].scsiId=id;images[id].deviceType=id==1?0:S2S_CFG_OPTICAL;
  settings[id].blockSize=id==1?512:2048;scsiDev.targets[id].cfg=&images[id];
  dirs[id]=entry.directory;fs::create_directories(sdroot/dirs[id]);
  fixture(dirs[id]+"/A.img",id);fixture(dirs[id]+"/B.img",id+10);
  assert(s760_scsi_collections_list(9,id,rows,100,&count,100)==0 && count==2);
  auto raw=(unsigned char *)rows;assert(std::string((char*)raw+2)=="A.img" && std::string((char*)raw+42)=="B.img");
  s760_scsi_mount first=0,second=0;unsigned kind=id==1?0:5,bytes=settings[id].blockSize;
  assert(s760_scsi_collections_select(9,id,0,kind,&first,100)==0 && first);
  assert(s760_scsi_mounted_block(9,first,0,0,data,bytes,100)==0 && ((unsigned char*)data)[0]==id);
  assert(s760_scsi_collections_select(9,id,1,kind,&second,100)==0 && second!=first);
  unsigned before=commands;assert(s760_scsi_mounted_block(9,first,0,0,data,bytes,100)==S760_BAD_HANDLE && commands==before);
  assert(s760_scsi_mounted_block(9,second,0,0,data,bytes,100)==0 && ((unsigned char*)data)[bytes-1]==id+10);
  if(id!=1){before=commands;assert(s760_scsi_mounted_block(9,second,1,0,data,bytes,100)==S760_READ_ONLY && commands==before);}
  force_open_fail=true;assert(s760_scsi_collections_select(9,id,0,kind,&first,100)==S760_IO && !first);force_open_fail=false;
  before=commands;assert(s760_scsi_mounted_block(9,second,0,0,data,bytes,100)==S760_BAD_HANDLE && commands==before);
  assert(s760_scsi_collections_select(9,id,0,kind,&first,100)==0);
  assert(s760_scsi_mounted_block(9,first,0,0,data,bytes,100)==0 && ((unsigned char*)data)[0]==id);
 }
 assert(readiness_checks==36); // 3 successful selections x 2 TURs x 6 targets
 use_dirs=false;assert(s760_scsi_collections_list(9,1,rows,100,&count,100)==S760_UNSUPPORTED && !count);
 std::cout<<"PASS SDK to actual Toolbox: six collections, recovery, stale handles, read-only\n";
}
