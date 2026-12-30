"""The portable reference remains authoritative. Build two exact ablations."""
from pathlib import Path
import subprocess,sys
orig=Path('native.cpp').read_text()
def replace(s,a,b):
 if s.count(a)!=1:raise RuntimeError(a)
 return s.replace(a,b)
a=replace(orig,'S bf(T x){','constexpr S slowbf(T x){')
a=replace(a,'guard(p>=-7&&p<=27);','if(p < -7 || p>27)return INT64_MIN;')
a=replace(a,'if(p<0)guard((sig&((1<<(-p))-1))==0);','if(p<0 && (sig&((1<<(-p))-1)))return INT64_MIN;')
a=replace(a,'const std::vector<S>& grid()',"""struct Values66 {
 S a[65536]{};
 constexpr Values66(){for(unsigned i=0;i<65536;i++)a[i]=slowbf(T(i));}
};
static constexpr Values66 table{};
inline S bf(T x){S a=table.a[x];guard(a!=INT64_MIN);return a;}
const std::vector<S>& grid()""")
a=replace(a,'for(int j=0;j<64;j++) t+=I(bf(row[j]))*q[j];','''I t1=0,t2=0,t3=0;
   for(int j=0;j<64;j+=4){
    t +=I(bf(row[j]))*q[j];t1+=I(bf(row[j+1]))*q[j+1];
    t2+=I(bf(row[j+2]))*q[j+2];t3+=I(bf(row[j+3]))*q[j+3];
   }
   t+=t1+t2+t3;''')
b='#include <immintrin.h>\n'+replace(a,'void pick(Head*',Path('fast/fuse.inc').read_text()+'\nvoid pick(Head*')
b=replace(b,'p[i].verify(state[i]);','''p[i].verify(state[i]);
   if(state[i]==1||state[i]==2){fuse(p[i],heads,i,g);continue;}''')
for name,src in [('lut',a),('fused',b)]:
 Path(name+'.cpp').write_text(src)
 subprocess.run(('g++ -std=c++17 -Wall -Wextra -Werror -march=haswell -ffp-contract=off -O3 -shared -fPIC '+name+'.cpp rans.cpp palette3.cpp -o '+name+'.so -lgmpxx -lgmp -lz').split(),check=True)
