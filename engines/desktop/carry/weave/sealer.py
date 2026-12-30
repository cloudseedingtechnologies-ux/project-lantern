"""Candidate construction for the existing Early receiver. Same read bytes and control flow."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path[:0]=[str(HERE),str(HOME/'stride')]
import basis as b
import trial
from trial import r,s,c,need,reader
from receiver import algebra as a
from collections import Counter
LEVELS=('Joined','Lanes','Modal','Subspace')
def compact(groups):
    """Choose signed reductions only where advantageous. Allow the unfactored list."""
    terms=[]
    misses=0
    if len(groups)>96:return [],0
    for P in groups:
        if not P:continue
        if len(P)>3 and all(sum(t[i]for t in P.values())==0 for i in range(4)):
            roots,h,f=a.reduce(P)
            misses+=f
            if len(h)+2*len(roots)<len(P):
                terms.append((roots,h))
                continue
        terms.append(((),P))
    return a.merge(terms),misses
def select(P,level):
    best=[];kind='-';score=(16001,7681,65)
    count=0;fails=0
    def visit(name,groups):
        nonlocal best,kind,score,count,fails
        if not groups:return
        count+=1
        packs,f=compact(groups);fails+=f
        q=(r.cost_bound(packs),r.total_size(packs),len(packs))
        if q<score and r.allowed(packs):
            best=packs;kind=name;score=q
    visit('whole',[P])
    if score[0]>2200:
        C=a.colors((*k,*z)for k,z in P.items())
        if 1<len(C)<=96:visit('grouped',C)
    if level>0 and score[0]>2200 and b.powers_vanish(P):
        seen=set()
        for label,make in [('axis',lambda p:b.EYE),('mode',b.frequent),('null',b.annihilator)][:level]:
            U=make(P)
            key=tuple(sorted(U))
            if key in seen:continue
            seen.add(key)
            visit(label,b.separate(P,U))
            if score[0]<=2200:break
    return best,kind,count,fails
def assemble(items,bins,P):
    mask=a.directions(P,c.bank.RAYS)
    data=r.compound(items)
    prefix=bytes([4,len(items)])+r.enc(len(data)+32,2,False)+r.enc(mask,20,False)
    rec=prefix.ljust(32,b'\0')+data+r.mass_fields(bins)
    need(len(rec)==r.total_size(items),'bytes')
    return rec.ljust(15872,b'\0')
def build(t,raw):
    k=LEVELS.index(t)
    bins,_=reader.table(raw);P=c.nz(bins)
    n=len(bins)
    packs=[];mode='-';trials=fails=0
    if n>128 and P:
        packs,mode,trials,fails=select(P,k)
    if not packs:
        tree,i=c.build(raw,'Ladder')
        return tree,dict(route='Ladder',keys=n,active=len(P),groups=0,terms=0,depth=0,quote=0,
                  bytes=i['length'],failed_divisions=fails,trials=trials)
    tree=assemble(packs,bins,P)
    return tree,dict(route=mode,keys=n,active=len(P),groups=len(packs),terms=sum(len(p)for _,p in packs),
         depth=sum(len(u)for u,_ in packs),quote=r.cost_bound(packs),bytes=r.total_size(packs),
         failed_divisions=fails,trials=trials)
def pilot(panel):
    tables=c.make();gen,seed=trial.matrix(panel)
    tallies=Counter()
    for name,fam,rows,qs in gen.generate(seed):
        raw=reader.pack(rows)
        tree,info=build('Subspace',raw)
        outcomes='';n=0
        for q in qs:
            z=r.read('Early',tree,tables,q)
            n+=z['credits']
            out=s.judge(z,s.oracle.reference(rows,q))['verdict']
            tallies[out]+=1;outcomes+=out[0]
        print(name,info['route'],info['trials'],info['terms'],info['depth'],outcomes,n,flush=True)
        if name[1:3]!='00':break
    print(tallies)
if __name__=='__main__':pilot(sys.argv[1])
