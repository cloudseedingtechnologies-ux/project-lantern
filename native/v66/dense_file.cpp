#include "baseline.cpp"
#include <unistd.h>
#include <climits>
extern "C" int densefile(int fd,long offset,const uint16_t*k,const uint16_t*v,unsigned n,const float*q,unsigned g,float*out,const uint16_t*ram){
 if(!k||!v||!q||!out||n>64||!(g==1||g==3)||offset<0||offset>LONG_MAX-131072)return -1;
 alignas(4096) uint16_t buf[65536];
 if(fd>=0){
  if(pread(fd,buf,sizeof(buf),offset)!=sizeof(buf))return -1;
  ram=buf;
 }
 if(!ram)return -1;
 alignas(64) float z[576*3];
 memset(out,0,64*g*4);
 for(int pass=0;pass<2;pass++){
  auto a=(const byte_t*)(ram+pass*32768),b=(const byte_t*)(pass?v:k);
  for(int j=0;j<2;j++){
   unsigned len=j?n:512,pos=j?512:0;
   auto p=j?b:a;
   if(!pass){
    if(g==1)consume<1,true,false>(nullptr,p,pos,len,512+n,q,z,out);
    else consume<3,true,false>(nullptr,p,pos,len,512+n,q,z,out);
   }else{
    if(g==1)consume<1,false,false>(nullptr,p,pos,len,512+n,q,z,out);
    else consume<3,false,false>(nullptr,p,pos,len,512+n,q,z,out);
   }
  }
  if(!pass)for(unsigned h=0;h<g;h++){
   auto s=z+h*(512+n);float m=*max_element(s,s+512+n),sum=0;
   for(unsigned i=0;i<512+n;i++){s[i]=expf(s[i]-m);sum+=s[i];}
   if(!(sum>0))return -1;
   for(unsigned i=0;i<512+n;i++)s[i]/=sum;
  }
 }
 for(unsigned i=0;i<64*g;i++)if(!isfinite(out[i]))return -1;
 return 0;
}
