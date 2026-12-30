#include <array>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
using namespace std;
// Floating heuristic only. The actual output must pass the independent post-check.
extern "C" int plan(int H,int P,const double*C,const double*limit,const int*minlevel,const int*exact12,int*out,int reps){
 if(H<1||H>16||P<1||P>65536||reps<1)return -1;
 const int lev[]={0,4,6,8,12,16};
 for(int h=0;h<H;h++)if(!isfinite(limit[h])||limit[h]<0)return -2;
 for(int j=0;j<P;j++)if(minlevel[j]<0||minlevel[j]>5)return -3;
 vector<double> D(6*P*H),r(6*P);
 vector<int> s(P);
 auto price=[&](int j,int l){return l==5&&exact12[j]?12:lev[l];};
 for(int rep=0;rep<reps;rep++){
  array<double,16> w{},used{},slack{};
  fill(out,out+P,5);int best=0;
  for(int j=0;j<P;j++)best+=price(j,5);
  for(int h=0;h<H;h++){
   w[h]=1./H;
   for(int j=0;j<P*6;j++){
    int idx=h*P*6+j;double f=C[idx];
    if(!isfinite(f)||f<0||(j%6==5&&f!=0))return -4;
    D[idx]=limit[h]>0?min(f/limit[h],1e6):(f>0?1e6:0.);
   }
  }
  for(int pass=0;pass<(H==1?1:2);pass++){
   fill(r.begin(),r.end(),0.);
   for(int h=0;h<H;h++)for(int i=0;i<6*P;i++)r[i]+=w[h]*D[h*P*6+i];
   double lo=0,hi=16.*P;
   for(int it=0;it<12;it++){
    double mid=(lo+hi)*.5;int val=0;
    for(int j=0;j<P;j++){
     int b=minlevel[j];double m=price(j,b)+mid*r[6*j+b];
     for(int l=b+1;l<6;l++){
      double u=price(j,l)+mid*r[6*j+l];
      if(u<m){b=l;m=u;}
     }
     s[j]=b;val+=price(j,b);
    }
    bool ok=true;
    for(int h=0;h<H;h++){
     double a=0;for(int j=0;j<P;j++)a+=D[(h*P+j)*6+s[j]];
     if(a>1)ok=false;
    }
    if(ok){hi=mid;if(val<best){best=val;copy(s.begin(),s.end(),out);}}else lo=mid;
   }
   double total=0;
   for(int h=0;h<H;h++){
    used[h]=0;
    for(int j=0;j<P;j++)used[h]+=D[(h*P+j)*6+out[j]];
    double x=max(used[h],.05);w[h]=x*x;total+=w[h];slack[h]=1-used[h];
   }
   for(int h=0;h<H;h++)w[h]/=total;
  }
  for(int j=0;j<P;j++){
   for(int l=minlevel[j];l<out[j];l++){
    bool ok=true;
    for(int h=0;h<H;h++){int i=(h*P+j)*6;if(D[i+l]-D[i+out[j]]>slack[h])ok=false;}
    if(ok){
     for(int h=0;h<H;h++){int i=(h*P+j)*6;slack[h]-=D[i+l]-D[i+out[j]];}
     out[j]=l;break;
    }
   }
  }
  for(int h=0;h<H;h++){
   double a=0;for(int j=0;j<P;j++)a+=C[(h*P+j)*6+out[j]];
   if(a>limit[h]){fill(out,out+P,5);break;}
  }
 }
 return 0;
}
