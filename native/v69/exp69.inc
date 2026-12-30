// Insert inside the reader namespace instead of the 13-step exp66().
// Requires the reference table a[13][64] of Q48 outward-rounded pairs.
// U is unsigned __int128. W is uint64_t. Q70 gap. No libm.
struct Table69: Table {
 static constexpr W unit=W(1)<<48;
 bool eligible=true;
 Table69(){
   // Sufficient bounds for exact digit fusion. Fail over to ordinary steps.
   W prior=0;
   for(int i=0;i<=7;i++){
     W dist=0;
     for(int j=0;j<64;j++){
       auto x=a[i][j];
       if(x.l>unit || x.h<x.l || x.h>unit+1 || (i>=4 && x.h>unit)){
         eligible=false; return;
       }
       if(j==0&&(x.l!=unit||x.h!=unit)){eligible=false;return;}
       dist=std::max(dist,std::max(unit-x.l,x.h>unit?x.h-unit:unit-x.h));
     }
     if(i>=4 && U(prior)*dist>=unit){eligible=false;return;}
     if(i>=3)prior+=dist+1;
   }
   if(prior>=unit)eligible=false;
 }
};
inline Pair exp66(U gap){
 constexpr W one=W(1)<<48;
 if(gap>=(U(64)<<70))return {0,1};
 static const Table69 t;
 W l=one,h=one;
 if(!t.eligible || (W(gap)&((W(1)<<18)-1))){
   for(int i=0;i<13;i++){
     const auto&x=t.a[i][gap&63];gap>>=6;
     l=U(l)*x.l>>48;h=(U(h)*x.h+one-1)>>48;
   }
 }else{
   // The first three digits are zero. Digit three multiplies the unit.
   W g=W(gap>>18);
   const auto&v=t.a[3][g&63];l=v.l;h=v.h;g>>=6;
   for(int i=4;i<8;i++){
     const auto&x=t.a[i][g&63];g>>=6;
     l=l+x.l-one;
     h=h+x.h-one+W((h<one)&(x.h<one));
   }
   for(int i=8;i<13;i++){
     const auto&x=t.a[i][g&63];g>>=6;
     l=U(l)*x.l>>48;h=(U(h)*x.h+one-1)>>48;
   }
 }
 return {l,std::min(h,one)};
}
