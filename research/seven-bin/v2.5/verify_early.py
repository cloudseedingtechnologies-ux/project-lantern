"""Alternate scalar and raw-row checks for the early window. No imports from reader."""
import sys,json,hashlib,math
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent/'dense'))
import dense25 as d
def run(src,target):
    # Verify exponential ROM and the continuous extension using Taylor remainder;
    # grid ROM floor+1, real extension any absolute 2^-16 enclosure.
    table=[]
    d.need(3*(1<<17)<math.factorial(19),'degree')
    for t in range(-64,65):
        e=sum(F(t,64)**j/math.factorial(j) for j in range(19))
        q=1+math.floor(e*(1<<17))
        l,h=d.expt(t)
        d.need(max(abs((q*d.S)-(l<<17)),abs((q*d.S)-(h<<17)))<=2*d.S,'exp band')
        table.append(q)
    cases=0;max_ppb=0;maxrows=0
    ledgers=json.loads((src/'bounds.json').read_text())
    for seed in (2412036,2512211,2512212):
        cumul={l:[] for l in range(-2,3)}
        rows=0;grams=[[0,0,0,0] for _ in range(5)]
        for n,(k,v,ix,signs) in enumerate(d.stream(seed,4095),1):
            p=60-k[0];rows+=int(p<=12)
            s=sum(v[1::2])-sum(v[::2])
            for l in cumul:
                a=p+2*abs(l)-l*sum(signs)//2;w=1<<(128-a)
                G=grams[l+2]
                if p<=12:
                    G[0]+=w
                    G[1]+=w*((s-128)*(16 if s>=128 else 121))
                else:
                    G[2]+=-(-w//(1<<96))
                    G[3]+=w
                if n<1024:continue
                m=G[0]>>96;j=G[1]>>96;z=G[2]
                d.need(rows<=512 and 0<m<2**42 and G[3]<=z<<96 and
                   G[0]==m<<96 and G[1]==j<<96 and j>=1152*121*z,'support')
                # independent form of relative debit
                err=F(16*11,4)*(F(1,65536)+F(11*z,4*m))
                bound=(257*err+1)/256+F(1,1<<30)
                d.need(bound<=F(1,10),'relative limit')
                report=math.ceil(bound*10**9)
                cumul[l].append([n,report,m,z,j])
                cases+=1;max_ppb=max(max_ppb,report);maxrows=max(maxrows,rows)
        for l in cumul:
            rec,=[x for x in ledgers if x['seed']==seed and x['L']==l]
            d.need(rec['max_rows']==rows and rec['worst']==max(r[1] for r in cumul[l]) and
                   rec['md']==d.sha(d.code(cumul[l]).encode()) and rec['fails']==0,'replay')
    d.need(cases==46080,'prefix count')
    result=dict(early=cases,ceiling_ppb=max_ppb,rows=maxrows,exp_rom=table)
    with target.open('x') as f:json.dump(result,f,indent=2,sort_keys=True);f.write('\n')
    print(cases,maxrows,max_ppb)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
