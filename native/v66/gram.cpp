// Fixed 128 by 64 seal-time certificate. The caller must supply the full arrays.
#include <gmpxx.h>
#include <cstdint>
#include <algorithm>
#include <climits>
static_assert(sizeof(unsigned long)==8);
using S=__int128;
using U=unsigned __int128;
static mpz_class big(S a){
 U v=a<0 ? U(-a) : U(a);
 mpz_class r=static_cast<unsigned long>(v>>64);r<<=64;r+=static_cast<unsigned long>(v);
 if(a<0)r=-r;
 return r;
}
static int64_t root(mpz_class const& a,unsigned n){
 mpz_class b;
 if(!mpz_root(b.get_mpz_t(),a.get_mpz_t(),n))++b;
 return b.fits_slong_p()?b.get_si():-1;
}
extern "C" int caps66(const int64_t*x,int64_t*out){
 if(!x||!out)return 1;
 S maxrow=0,leak=0,G[64][64]={};
 int64_t l[64]={};
 for(int i=0;i<128;i++){
   auto row=x+i*64;
   S r=0;
   for(int j=0;j<64;j++){
     int64_t a=row[j];
     if(a<-(1LL<<53)||a>(1LL<<53))return 2;
     r+=S(a)*a;l[j]+=a;
     for(int k=0;k<=j;k++)G[j][k]+=S(a)*row[k];
   }
   maxrow=std::max(maxrow,r);
 }
 mpz_class g[64][64],sum=0;
 for(int i=0;i<64;i++){
   leak+=S(l[i])*l[i];
   for(int j=0;j<=i;j++){
    g[i][j]=big(G[i][j]);if(i!=j)g[j][i]=g[i][j];
   }
 }
 for(int i=0;i<64;i++)for(int j=0;j<=i;j++){
   mpz_class h=0;
   for(int k=0;k<64;k++)mpz_addmul(h.get_mpz_t(),g[i][k].get_mpz_t(),g[j][k].get_mpz_t());
   sum+=(i==j?1:2)*h*h;
 }
 out[0]=root(sum,8);out[1]=root(big(maxrow),2);out[2]=root(big(leak),2);
 return *std::min_element(out,out+3)<0?3:0;
}
