#include "env.hpp"
#include "upstream_functions.inc"
#include "BlueSCSI_Toolbox.cpp"
void require(bool ok){if(!ok)throw std::runtime_error("collection assertion");}
void cmd(int id,int op,int index=0){memset(scsiDev.cdb,0,16);scsiDev.cdb[0]=op;scsiDev.cdb[1]=index;scsiDev.target=&scsiDev.targets[id];scsiDev.status=0;scsiDev.dataLen=0;require(scsiToolboxCommand()==1);}
void file(std::string path,int byte){fs::create_directories((sdroot/path).parent_path());std::ofstream out(sdroot/path,std::ios::binary);out<<std::string(4096,char(byte));}
int main(int argc,char**argv){try{
 require(argc==2);sdroot=fs::absolute(argv[1]);fs::create_directories(sdroot);
 for(int i=1;i<=6;i++){images[i].scsiId=i;scsiDev.targets[i].cfg=&images[i];images[i].deviceType=i==1?0:2;settings[i].blockSize=i==1?512:2048;dirs[i]=(i==1?"HD":"CD")+std::to_string(i)+"0";
 file(dirs[i]+"/A.img",i);file(dirs[i]+"/B.img",i+10);file("CD"+std::to_string(i)+"/Legacy.img",99);}
 for(int enabled=0;enabled<=1;enabled++){use_dirs=enabled;
 for(int id=1;id<=6;id++){
 cmd(id,0xd9,1);require(bool(scsiDev.data[1]&8)==bool(enabled));
 require(scsiDev.dataLen>=8);
 if(enabled){require(memcmp(scsiDev.data+2,"S7CD",4)==0);require(scsiDev.data[6]==1&&scsiDev.data[7]==0);}
 else {for(int b=2;b<8;b++)require(scsiDev.data[b]==0);}
 cmd(id,0xda);require(scsiDev.data[0]==(enabled?2:1));
 cmd(id,0xd7);require(scsiDev.dataLen==(enabled?80:40));require(std::string((char*)scsiDev.data+2)==(enabled?"A.img":"Legacy.img"));
 cmd(id,0xd8,enabled?1:0);require(scsiDev.status==0);require(images[id].deviceType==(id==1?0:2));
 uint8_t b=0;images[id].file.read(&b,1);require(b==(enabled?id+10:99));
 auto previous=images[id].opened;cmd(id,0xd8,99);require(scsiDev.status==CHECK_CONDITION);require(images[id].opened==previous);
 }}
 // No configured directory retains legacy selection even when enabled.
 dirs[1]="";cmd(1,0xda);require(scsiDev.data[0]==1);cmd(1,0xd8);require(images[1].opened=="CD1/Legacy.img");
 // Shared working directory never redirects the image picker.
 strcpy(g_toolbox_dir_override,"HD10");cmd(2,0xd8);require(images[2].opened=="CD20/A.img");
 // Reject truncation and missing directories rather than silently falling back.
 dirs[1]=std::string(31,'X');for(int op:{0xda,0xd7,0xd8}){cmd(1,op);require(scsiDev.status==CHECK_CONDITION);}
 dirs[1]="Missing";cmd(1,0xd8);require(scsiDev.status==CHECK_CONDITION);
 force_open_fail=true;cmd(2,0xd8);require(scsiDev.status==CHECK_CONDITION);force_open_fail=false;cmd(2,0xd8);require(scsiDev.status==0);
 std::cout<<"PASS six targets, legacy, capabilities, indices, class, bounds, failures, recovery\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what();return 1;}}
