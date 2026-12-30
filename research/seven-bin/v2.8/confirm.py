import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extra import allcases
from replay import *
import predicate,contact,final_arm
from math import comb
from collections import Counter
def cases():
    for s in ['main','rotated','pair','probe','curve']:
        for g,f,l,t,r in allcases(s):yield s,f,l,t,r
    for name,t,r in contact.samples():yield 'contact','contact',name,t,r
def check(path):
    # Unrestricted reference with separate packed margin polynomial.
    rom=(base/'evidence/final.bin').read_bytes()
    with open(path,'x')as out:
        wr=csv.writer(out,lineterminator='\n')
        wr.writerow('study key name truth pass route words_hash proof_hash'.split())
        for i,(s,f,l,t,r) in enumerate(cases()):
            k=ident(t,r)
            bank,_,_=data(r,t)
            z,ok,way,m=predicate.certify(bank,t,rom)
            d,n=full._collect(r,t)
            nearest,feasible,p=full.solve(r,t)
            need(z==nearest and (not ok or feasible),'oracle')
            groups=Counter(n);lookup={}
            for v,x in zip(n,z):need(lookup.setdefault(v,x)==x,'group')
            zindices=[full.M+(-(x&32767)if x>>15 else x) for x in lookup.values()]
            if t:
                a=full._margin(d,groups,zindices)
                vals=[sum(a[h]*comb(h,j)for h in range(j,13))<<j for j in range(13)]
                seq=tuple(sum(vals[:j+1])for j in range(13))
                need((min(seq)>=0)==(way!='simplex'),'prefixes')
                need((not any(seq))==(way=='identity'),'zero')
            else:
                # The power-sum referee collapses T=0 into bin zero.
                need(ok==feasible,'exact case')
            if way=='simplex':
                L=final_arm.lower_from_image(t,rom);delta=final_arm.delta(t)
                cols=[L]+[tuple(y+delta*(k==j) for k,y in enumerate(L))for j in range(1,7)]
                need(dense_alt(bank,t,cols,z)==m,'margin')
            wr.writerow([s,k,l,int(feasible),int(ok),way,sha(bytes.fromhex(pack(z))),sha(dump(m))])
            if i%2000==0:print(i,flush=True)
    print('PASS',i+1)
if __name__=='__main__':check(sys.argv[1])
