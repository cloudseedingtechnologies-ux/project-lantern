#include "lantern.cpp"
#include <random>
#include <iostream>
int main(){
 mt19937 rng(137);
 for(int t=0;t<128;t++){
 int n=1+t%8,g=t%2?1:3,hot=t%33;
 vector<Entry> heads(2*n);vector<byte_t> raw,packet;
 vector<float> q(g*64);for(auto& f:q)f=(int(rng()%129)-64)/512.f;
 for(int pass=0;pass<2;pass++){
  for(int j=0;j<n;j++){
   uint16_t a[8192],back[8192];byte_t b[16384];float ex[8192];
   for(auto& v:a)v=(rng()%16+54)*256+rng()%256;
   int exc=rng()%19;for(int k=0;k<exc;k++)a[k]=0;
   Entry& h=heads[pass*n+j];int m=encode(a,&h,b,0);
   if(!verify(&h,b,m)||verify(&h,b,m-1))return 1;
   expand(&h,b,back);unpack(&h,b,ex);
   for(int k=0;k<8192;k++){uint32_t z;memcpy(&z,&ex[k],4);if(z!=(uint32_t(a[k])<<16)||back[k]!=a[k])return 2;}
   packet.insert(packet.end(),b,b+m);raw.insert(raw.end(),(byte_t*)a,(byte_t*)(a+8192));
  }
  packet.resize(packet.size()+hot*128);raw.resize(raw.size()+hot*128);
 }
 vector<Entry> plain(2*n);vector<float>x(64*g),y(64*g);
 if(run(plain.data(),raw.data(),n,hot,g,q.data(),x.data(),0,1)<0)return 3;
 for(int m=0;m<3;m++){
  if(run(heads.data(),packet.data(),n,hot,g,q.data(),y.data(),m,1)<0||memcmp(x.data(),y.data(),x.size()*4))return 4;
 }
 }
 cout<<"128 mixed-format cases passed\n";
}
