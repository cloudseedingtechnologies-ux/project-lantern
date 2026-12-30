"""Make two comparison builds from unmodified V66, retaining its output checks."""
from pathlib import Path
import sys,hashlib
base=Path('base/native.cpp').read_bytes()
if hashlib.sha256(base).hexdigest()!='4413911a17900e09cf1cec19b2299dce023d07c28ac18035c12c3c9724d83c3a':raise ValueError('wrong V66')
base=base.decode()
d=Path(sys.argv[1])
def change(src,a,b):
    if src.count(a)!=1:raise ValueError(a)
    return src.replace(a,b)
def write(s,tag):
    for a in ['gate66','stream66','probe66','lantern']:
        s=s.replace(a,a+tag)
    (d/(tag+'.cpp')).write_text(s)
lo=base.index('  I z[576];W hi=0;')
hi=base.index('  I mx=*std::max_element',lo)
s=base[:lo]+'  W hi=0;\n'+base[hi:]
s=change(s,'const T*hk,const T*hv,const T*k,const S*q,Page*p','const T*hv,const I*z,Page*p')
s=change(s,' for(unsigned i=0;i<g;i++)heads[i].init(n,hk,hv,k,q+64*i,p);','''
 I z[3*576];
 auto runscore=[&](const T* keys,unsigned count,I* dest){
   if(g==1)return score69::score<1>(keys,count,q,dest,576);
   if(g==2)return score69::score<2>(keys,count,q,dest,576);
   return score69::score<3>(keys,count,q,dest,576);
 };
 guard(runscore(hk,n,z)&&runscore(k,512,z+n));
 for(unsigned i=0;i<g;i++)heads[i].init(n,hv,z+i*576,p);''')
vec=s
s=change(base,'S bf(T x){','constexpr S slowbf(T x){')
s=change(s,'guard(p>=-7&&p<=27);','if(p< -7||p>27)return INT64_MIN;')
s=change(s,'if(p<0)guard((sig&((1<<(-p))-1))==0);','if(p<0 && (sig&((1<<(-p))-1)))return INT64_MIN;')
s=change(s,'const std::vector<S>& grid()', '''struct Lookup{
 S table[65536]{};
 constexpr Lookup(){for(unsigned a=0;a<65536;a++)table[a]=slowbf(T(a));}
};
static constexpr Lookup lut{};
inline S bf(T x){S a=lut.table[x];guard(a!=INT64_MIN);return a;}
const std::vector<S>& grid()''')
s=change(s,'for(int j=0;j<64;j++) t+=I(bf(row[j]))*q[j];','''I u=0,v=0,w=0;
   for(int j=0;j<64;j+=4){
    t+=I(bf(row[j]))*q[j];u+=I(bf(row[j+1]))*q[j+1];
    v+=I(bf(row[j+2]))*q[j+2];w+=I(bf(row[j+3]))*q[j+3];
   }
   t+=u+v+w;''')
write(s,'lut')

# Use the same scalar table for value words on both sides of the comparison.
vec=vec[:vec.index('S bf(T x){')]+s[s.index('constexpr S slowbf(T x){'):s.index('const std::vector<S>& grid()')]+vec[vec.index('const std::vector<S>& grid()'):]
write('#include "score69.hpp"\n'+vec,'vec')
start=vec.index('Pair exp66(U gap){')
end=vec.index('using Vec=',start)
fast=vec[:start]+'#include "exp69.inc"\n'+vec[end:]
write('#include "score69.hpp"\n'+fast,'fast')
