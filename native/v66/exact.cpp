// Exact BF16 one-request baseline. Use the same FP32 dense code and reduction order.
#include "dense_file.cpp"
extern "C" int unpack3(const uint8_t*,unsigned,uint16_t*);
extern "C" uint32_t framecrc(const uint8_t*p,unsigned n){
 if(n%8)return 0;
 uint64_t c=~uint32_t(0);
 for(unsigned i=0;i<n;i+=8){uint64_t x;memcpy(&x,p+i,8);c=_mm_crc32_u64(c,x);}
 return ~uint32_t(c);
}
extern "C" int fullexact(int fd,long offset,const uint16_t*k,const uint16_t*v,unsigned n,const float*q,unsigned g,float*out,const uint8_t*ram){
 if(offset<0||offset>LONG_MAX-131072)return -1;
 constexpr unsigned length=23*4096;
 alignas(4096) uint8_t buf[length];alignas(64) uint16_t words[65536];
 if(fd>=0){
  if(pread(fd,buf,length,offset)!=length)return -1;
  ram=buf;
 }
 if(!ram||memcmp(ram,"FULL",4))return -1;
 uint32_t h[3];memcpy(h,ram+4,12);
 if(h[0]>length-16||h[1]>length-16-h[0]||h[2]!=framecrc(ram+16,length-16))return -1;
 if(unpack3(ram+16,h[0],words)||unpack3(ram+16+h[0],h[1],words+32768))return -1;
 return densefile(-1,0,k,v,n,q,g,out,words);
}
