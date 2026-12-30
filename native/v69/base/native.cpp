// V66 CPU proof reader, trusted seal and immutable lifetime. LE 64-bit Linux.
// The caller owns the input frame, h*64 hot keys/values, g*64 Q40 queries,
// g*64 Q45 result and 7 uint32 counters. Return 0 only for a certified result.
// The interface is for internal trusted buffers. Check status before consuming outputs.
#include <gmpxx.h>
#include <zlib.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <chrono>
#include <unistd.h>
#include <cstdlib>
#include <climits>
extern "C" int rdecode(const uint8_t*,unsigned,uint16_t*);
extern "C" int unpack3(const uint8_t*,unsigned,uint16_t*);
namespace lantern{
using U=unsigned __int128;using I=__int128;using W=uint64_t;using S=int64_t;
using B=uint8_t;using T=uint16_t;using N=uint32_t;
constexpr W R=W(1)<<60, scale=W(1)<<45;
template<class X> X get(const B*b){X t;memcpy(&t,b,sizeof(X));return t;}
void guard(bool ok){if(!ok)throw 1;}
S bf(T x){
 int p=((x>>7)&255)-104;
 if(!(x&0x7fff))return 0;
 guard(p>=-7&&p<=27);
 S sig=128+(x&127);
 if(p<0)guard((sig&((1<<(-p))-1))==0);
 S a=p<0?(sig>>(-p)):(sig<<p);
 return (x>>15)?-a:a;
}
const std::vector<S>& grid(){
 static const auto g=[](){
  std::vector<S> v{0,0};
  for(T h=97;h<=131;h++)
   for(T i=0;i<128;i++){
    if(h<104&&((128+i)&((1<<(104-h))-1)))continue;
    S a=bf(T((h<<7)|i));v.push_back(a);v.push_back(-a);
   }
  std::sort(v.begin(),v.end());return v;
 }();return g;
}
W ceilroot(U a){
 if(!a)return 0;
 W x=std::sqrt(double(a));
 while(U(x)*x<a)x++;
 while(U(x-1)*(x-1)>=a)x--;
 return x;
}
mpz_class big(I a){
 U v=a<0?U(-a):U(a);
 mpz_class b=static_cast<W>(v>>64);b<<=64;b+=static_cast<W>(v);
 if(a<0)b=-b;
 return b;
}
struct Pair{W l,h;};
Pair slow_exp(U gap){
 // e^(-gap/2^70) on a Q48 output grid. Integer Taylor enclosure.
 if(gap>=(U(64)<<70))return {0,1};
 W y=gap>>17,z=(gap+131071)>>17; // divide by 128, Q60
 W a=R,b=R;I l=R,h=R;
 for(W j=1;j<=18;j++){
  U den=U(R)*j;
  a=U(a)*y/den;b=(U(b)*z+den-1)/den;
  if(j&1){l-=b;h-=a;}else{if(j<18)l+=a;h+=b;}
 }
 guard(0<l&&l<=h);
 for(int i=0;i<7;i++){l=l*l/R;h=(h*h+R-1)/R;}
 return {W(l)>>12,W(h+4095)>>12};
}
struct Table{
 Pair a[13][64];
 Table(){
  for(int i=0;i<13;i++)for(int j=0;j<64;j++)
    a[i][j]=slow_exp(U(j)<<(6*i));
 }
};
Pair exp66(U gap){
#ifdef TAYLOR
 return slow_exp(gap);
#else
 if(gap>=(U(64)<<70))return {0,1};
 static const Table t;
 const W one=W(1)<<48;
 W l=one,h=one;
 for(int i=0;i<13;i++){
   const auto&x=t.a[i][gap&63];gap>>=6;
   l=U(l)*x.l>>48;
   h=(U(h)*x.h+one-1)>>48;
 }
 return {l,std::min(h,one)};
#endif
}
using Vec=std::array<I,64>;
struct Page{
 S lo[64],span[64],mean[64];W c[4][3]={};
 const B* b;const B* header;
 unsigned len=0,seen=0;
 void init(const B*h,const B*data){
  b=data;header=h;guard(h[384]<=30&&h[385]<=30);
  len=get<T>(h+386);guard(len<=4096);
  for(int j=0;j<64;j++){
   lo[j]=bf(get<T>(h+j*2));span[j]=bf(get<T>(h+128+j*2))-lo[j];guard(span[j]>=0);
   mean[j]=S(get<int16_t>(h+256+j*2))*(S(1)<<(8+h[384]));
  }
  for(int i=0;i<9;i++)c[i/3][i%3]=W(get<N>(h+400+4*i))<<h[385];
 }
 void verify(unsigned s){
  guard(s>=seen&&s<=3);
  for(;seen<s;seen++)guard(crc32(0,b+4096*seen,4096)==get<N>(header+388+4*seen));
 }
 void exact(S*v){
  const auto&g=grid();auto ptr=b+8192;unsigned ofs=0;
  for(unsigned i=0;i<128;i++){
   unsigned left[64],base[64];mpz_class a=1;
   for(int j=0;j<64;j++){
    auto idx=32*i+j/2;unsigned s=(j&1)?0:4;
    unsigned code=(((b[idx]>>s)&15)<<4)|((b[idx+4096]>>s)&15);
    guard(span[j]!=0||code==0);
    S low=lo[j]+(span[j]*code+255)/256,hi=(code==255||!span[j])?lo[j]+span[j]+1:lo[j]+(span[j]*(code+1)+255)/256;
    auto it=std::lower_bound(g.begin(),g.end(),low);
    left[j]=it-g.begin();base[j]=std::lower_bound(it,g.end(),hi)-it;
    guard(base[j]>0);a*=base[j];
   }
   unsigned n=0;
   if(a!=1){a--;n=(mpz_sizeinbase(a.get_mpz_t(),2)+7)/8;}
   guard(ofs+n<=len);
   mpz_import(a.get_mpz_t(),n,-1,1,0,0,ptr+ofs);ofs+=n;
   for(int j=63;j>=0;j--){
    auto off=mpz_tdiv_q_ui(a.get_mpz_t(),a.get_mpz_t(),base[j]);
    v[i*64+j]=g[left[j]+off]*32768;
   }
   guard(a==0);
  }
  guard(ofs==len);
 }
 void restore(S*v){
  if(seen==3){exact(v);return;}
  // caller handles zero level separately
  S sum[64]={};
  for(int i=0;i<8192;i++){
   int j=i/2,s=(i&1)?0:4,a=(b[j]>>s)&15;
   if(seen==2)a=a*16+((b[4096+j]>>s)&15);
   v[i]=a;sum[i%64]+=a;
  }
  for(int i=0;i<8192;i++){
   int j=i%64;
   v[i]=mean[j]+(128*v[i]-sum[j])*span[j]*(seen==1?16:1);
  }
 }
};
void charge(const W*src,const Page&p,U*out){
 W w[128];std::copy(src,src+128,w);std::sort(w,w+128);
 W sum=0,abs=0;U ss=0;
 for(W v:w){sum+=v;ss+=U(v)*v;abs+=v>w[64]?v-w[64]:w[64]-v;}
 for(int l=0;l<4;l++)out[l]=U(abs)*p.c[l][1]+U(w[64])*p.c[l][2];
 W t=sum;unsigned last=0;
 for(unsigned n:{0,1,2,4,8,16,32,64}){
  for(unsigned i=last;i<n;i++){
   W v=w[127-i];ss-=U(v)*v;t-=v;
  }
  last=n;W a=w[127-n],s=t+n*a;
  W d=ceilroot((128*(ss+U(n)*a*a)-U(s)*s)*128);
  for(int j=0;j<3;j++){
   auto c=p.c[j];
   out[j]=std::min(out[j],(U(d)*c[0]+U(s)*c[2]+127)/128+U(sum-s)*c[1]);
  }
 }
}
struct Head{
 W low=0,high=0,w[576],sums[4]={};U E[4][4],gap;
 Vec hot{},v;
 void init(unsigned n,const T*hk,const T*hv,const T*k,const S*q,Page*p){
  I z[576];W hi=0;
  for(int j=0;j<64;j++)guard(q[j]>-S(scale)&&q[j]<S(scale));
  for(unsigned i=0;i<n+512;i++){
   I t=0;auto row=i<n?hk+i*64:k+(i-n)*64;
   for(int j=0;j<64;j++) t+=I(bf(row[j]))*q[j];
   z[i]=t;
  }
  I mx=*std::max_element(z,z+n+512);
  for(unsigned i=0;i<n+512;i++){
   auto a=exp66(mx-z[i]);W b=a.l;low+=b;hi+=a.h;
   if(i<n){
    for(unsigned j=0;j<64;j++)hot[j]+=I(b)*bf(hv[i*64+j])*32768;
   }else{w[i-n]=b;sums[(i-n)/128]+=b;}
  }
  guard(low>0&&hi>=low);
  high=hi;gap=U(high-low)*256*scale;v=hot;
  for(int i=0;i<4;i++){
   charge(w+i*128,p[i],E[i]);
   for(int j=0;j<64;j++)v[j]+=I(sums[i])*p[i].mean[j];
  }
 }
 U cost(const unsigned*state)const{
  U e=gap;for(int i=0;i<4;i++)e+=E[i][state[i]];return e;
 }
 bool accept(unsigned t,U cost,S*out,bool adjust){
  W a=10000-t*t;
  // Q45 trial. Floor toward zero per component. Clear all factors in final comparison.
  mpz_class Z=0;
  for(int j=0;j<64;j++){
   I num=v[j]/I(low);guard(num>-(I(1)<<59)&&num<(I(1)<<59));
   // Complete in exact arithmetic for the independent-ball model.
   // Actual Q45 division still has to pass both rounded endpoint tests below.
   I chosen=adjust ? (2*I(a)*v[j])/(100*(I(100+t)*low+I(100-t)*high)) : num;
   guard(chosen>-(I(1)<<59)&&chosen<(I(1)<<59));out[j]=S(chosen);
   auto zz=big(out[j]);Z+=zz*zz;
  }
  if(!Z)return false;
  mpz_class Y=big(cost);Y*=a;Y*=Y;
  for(W d:{low,high}){
   mpz_class X=0;
   for(int j=0;j<64;j++){
    mpz_class e=big(v[j])*a-big(I(d)*out[j])*10000;
    X+=e*e;
   }
   mpz_class H=Z*d*d*t*t*10000-X-Y;
   if(H<0||H*H<4*X*Y)return false;
  }
  return true;
 }
};
void pick(Head*heads,unsigned g,unsigned t,unsigned*state,unsigned safety){
 double limits[3];
 for(unsigned i=0;i<g;i++){
  double r=0;for(I x:heads[i].v)r+=double(x)*double(x);
  limits[i]=std::sqrt(r)*t*safety*.0001;
 }
 unsigned best=13,d[4]={3,3,3,3};
 for(unsigned j=0;j<256;j++){
  unsigned q[4]={j>>6,(j>>4)&3,(j>>2)&3,j&3};
  unsigned s=q[0]+q[1]+q[2]+q[3];
  if(s>=best)continue;
  bool ok=true;
  for(int k=0;k<4;k++)if(q[k]<state[k])ok=false;
  for(unsigned k=0;k<g&&ok;k++)if(double(heads[k].cost(q))>limits[k])ok=false;
  if(ok){best=s;std::copy(q,q+4,d);}
 }
 std::copy(d,d+4,state);
}
int run(const B*buf,unsigned bytes,unsigned mode,const T*hk,const T*hv,unsigned n,const S*q,unsigned g,unsigned t,S*out,N*report,int fd=-1,long offset=0,int pf=-1){
 guard(mode==1||mode==2);unsigned cnt=10+mode;
 guard(bytes==(cnt+12)*4096&&n<=64&&g>=1&&g<=3&&t>0&&t<100);
 // Optional plane-major file order. A single initial read, then contiguous extensions.
 unsigned filled=0,calls=0;
 auto fill=[&](unsigned target){
   guard(fd>=0&&target<=12&&pf>=0);
   if(calls&&target<=filled)return;
   alignas(4096) B tmp[24*4096];
   unsigned start=calls?cnt+filled:0;
   auto len=(cnt+target-start)*4096;
   guard(pread(fd,tmp,len,offset+start*4096)==ssize_t(len));
   auto dst=const_cast<B*>(buf);
   if(!calls)memcpy(dst,tmp,4096*cnt);
   for(unsigned j=filled;j<target;j++){
    unsigned loc=3*(3-j%4)+j/4;
    memcpy(dst+4096*(cnt+loc),tmp+4096*(cnt+j-start),4096);
   }
   calls++;filled=target;
 };
 if(pf>=0)fill(unsigned(pf));
 else if(fd>=0)guard(pread(fd,const_cast<B*>(buf),cnt*4096,offset)==ssize_t(cnt*4096));
 unsigned end=4096*cnt-4;
 guard(!memcmp(buf,"L66",3)&&buf[3]==mode&&crc32(0,buf,end)==get<N>(buf+end));
 unsigned len=get<N>(buf+4);guard(len<=end-1752);
 T k[32768];
 guard((mode==1?rdecode:unpack3)(buf+1752,len,k)==0);
 Page p[4];Head heads[3];
 for(int i=0;i<4;i++)p[i].init(buf+8+i*436,buf+4096*(cnt+3*i));
 for(unsigned i=0;i<g;i++)heads[i].init(n,hk,hv,k,q+64*i,p);
 unsigned state[4]={};
 pick(heads,g,t,state,96);
 for(int round=0;round<=2;round++){
  for(unsigned i=0;i<g;i++)heads[i].v=heads[i].hot;
  if(pf>=0){
   unsigned prefix=0;
   for(unsigned i=0;i<4;i++)if(state[i])prefix=std::max(prefix,4*state[i]-i);
   fill(prefix);
  }
  for(int i=0;i<4;i++){
   if(pf<0&&fd>=0&&p[i].seen<state[i]){
     auto nbytes=4096*(state[i]-p[i].seen);
     auto pos=4096*(cnt+i*3+p[i].seen);
     guard(pread(fd,const_cast<B*>(buf)+pos,nbytes,offset+pos)==ssize_t(nbytes));
   }
   p[i].verify(state[i]);
   S data[8192];if(state[i])p[i].restore(data);
   for(unsigned h=0;h<g;h++){
    auto&head=heads[h];
    if(state[i]){
     for(int r=0;r<128;r++)for(int j=0;j<64;j++)head.v[j]+=I(head.w[i*128+r])*data[r*64+j];
    }else for(int j=0;j<64;j++)head.v[j]+=I(head.sums[i])*p[i].mean[j];
   }
  }
  bool accepted=true;unsigned moved=0;
  for(unsigned h=0;h<g;h++){
   auto&head=heads[h];U e=head.cost(state);
   if(!head.accept(t,e,out+h*64,false)){
    if(!head.accept(t,e,out+h*64,true)){accepted=false;break;}
    moved++;
   }
  }
  if(accepted){
   std::copy(state,state+4,report);
   report[4]=round;report[5]=moved;report[6]=cnt+state[0]+state[1]+state[2]+state[3];
   if(pf>=0){report[7]=cnt+filled;report[8]=calls;}
   return 0;
  }
  unsigned prev[4];std::copy(state,state+4,prev);
  pick(heads,g,t,state,95);
  if(round||std::equal(prev,prev+4,state))std::fill(state,state+4,3u);
 }
 return 1;
}
}
extern "C" int gate66(const uint8_t*b,unsigned bytes,unsigned mode,const uint16_t*hk,const uint16_t*hv,unsigned n,const int64_t*q,unsigned g,unsigned t,int64_t*out,uint32_t*report){
 if(!b||!hk||!hv||!q||!out||!report)return -1;
 try{return lantern::run(b,bytes,mode,hk,hv,n,q,g,t,out,report);}catch(...){return -1;}
}

extern "C" int filegate66(int fd,long offset,unsigned mode,const uint16_t*hk,const uint16_t*hv,unsigned n,const int64_t*q,unsigned g,unsigned t,int64_t*out,uint32_t*report){
 if(fd<0||offset<0||offset>(LONG_MAX-1048576)||!hk||!hv||!q||!out||!report)return -1;
 alignas(4096) uint8_t buf[24*4096]={};
 try{return lantern::run(buf,(22+mode)*4096,mode,hk,hv,n,q,g,t,out,report,fd,offset);}catch(...){return -1;}
}

// As filegate66, but expects the plane-major order from transport.py and NINE counters.
extern "C" int stream66(int fd,long offset,unsigned mode,unsigned pf,const uint16_t*hk,const uint16_t*hv,unsigned n,const int64_t*q,unsigned g,unsigned t,int64_t*out,uint32_t*report){
 if(fd<0||offset<0||offset>(LONG_MAX-1048576)||pf>12||!hk||!hv||!q||!out||!report)return -1;
 alignas(4096) uint8_t buf[24*4096]={};
 try{return lantern::run(buf,(22+mode)*4096,mode,hk,hv,n,q,g,t,out,report,fd,offset,int(pf));}catch(...){return -1;}
}
// Validation only, gaps in [0, 2^127).
extern "C" int probe66(uint64_t h,uint64_t l,uint64_t*out){
 if(!out||h>>63)return -1;
 auto p=lantern::exp66((lantern::U(h)<<64)+l);
 out[0]=p.l;out[1]=p.h;return 0;
}
