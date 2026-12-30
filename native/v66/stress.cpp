#include "native.cpp"
#include <fstream>
#include <iostream>
#include <sstream>
using namespace lantern;
int main(){
 std::ifstream f("test.dat",std::ios::binary);
 int tested=0,bad=0;
 while(f.peek()!=EOF){
  unsigned h[4];f.read((char*)h,16);
  unsigned m=h[0],n=h[1],s=h[2],g=h[3];
  guard(m>=1&&m<=2&&n==4096*(22+m)&&s<=64&&g>=1&&g<=3);
  std::vector<B>b(n);std::vector<T>kv(128*s);std::vector<S> q(64*g),y(64*g);
  f.read((char*)b.data(),n);f.read((char*)kv.data(),kv.size()*2);f.read((char*)q.data(),q.size()*8);guard(f.good());
  N r[7];
  auto go=[&](unsigned bytes,unsigned t){return gate66(b.data(),bytes,m,kv.data(),kv.data()+64*s,s,q.data(),g,t,y.data(),r);};
  for(unsigned t:{5,10,15}){
   guard(go(n,t)==0);tested++;
   for(auto j:r)std::cout<<j<<" ";
   for(auto z:y)std::cout<<z<<" ";
   std::cout<<"\n";
  }
  for(unsigned i=0;i<10+m;i++){
   b[4096*i]^=1;guard(go(n,10)<0);b[4096*i]^=1;bad++;
  }
  guard(go(n-1,10)<0&&go(n,0)<0&&go(n,100)<0);bad+=3;
  q[0]=S(1)<<45;guard(go(n,10)<0);bad++;
 }
 guard(tested==108);std::cout<<"runs "<<tested<<" negative controls "<<bad<<"\n";
}
