"""Third offline reading from the 14,336 active wire bytes plus all zero padding.
Recompute *before* looking at reference labels. Save rigorous relative error endpoints.
"""
from pathlib import Path
from math import isqrt
import sys,csv,lzma,hashlib,json
from collections import Counter
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'orbit_prior'/'deliver')]
import taylor as t,cohort
M=10**200
D=t.DIGITS
def square(l,u):
    return (0 if l<=0<=u else min(l*l,u*u)),max(l*l,u*u)
def gap(box,k):
    # Returns integers enclosing (eta - 1/10) * M. Zero has no relative ratio.
    lo=hi=amin=amax=0
    for (l,u),word in zip(box,k,strict=True):
        a,b=square(l,u);lo+=a;hi+=b
        z=t.decode(word)<<D
        a,b=square(l-z,u-z);amin+=a;amax+=b
    if hi==0:
        t.require(amin==amax==0,'zero')
        return None
    t.require(lo>0,'norm')
    return isqrt((M*M*amin)//hi)-M//10,1+isqrt((M*M*amax)//lo)-M//10
def words(k):return ' '.join(f'{w:04x}'for w in k)
def parse(s):return tuple(int(w,16)for w in s.split())
def evaluate(root):
    with (root/'streams.csv').open()as f:
        heads=list(csv.DictReader(f))
    import io
    with lzma.open(root/'wires.xz','rb')as fs,lzma.open(root/'decisions.csv.xz','rt')as led:
        source=csv.DictReader(led)
        for h in heads:
            wire=fs.read(20480)
            t.require(hashlib.sha256(wire).hexdigest()==h['raw'],'raw')
            ref=t.Original(cohort.unpack(wire))
            for j in range(1,int(h['queries'])+1):
                row=next(source)
                a,b=int(row['a']),int(row['b'])
                data=ref.check(a,b,None)
                vals=gap(data['box'],data['nearest'])
                if vals:
                    l,u=vals
                    t.require(l<=u and ((l>0 and data['feasible']=='IMPOSSIBLE')or(u<=0 and data['feasible']=='POSSIBLE')),'margin')
                else:l=u=''
                bound=0
                for idx,m in enumerate(('Direct','Near','Far','Relay','Orbit','Split','Switch')):
                    if idx:row=next(source)
                    t.require((row['method'],row['id'],int(row['ordinal']),int(row['a']),int(row['b']))==
                         (m,h['id'],j,a,b),'identity')
                    t.require((words(data['nearest']),data['feasible'],data['zeros'],data['ties'])==
                         (row['nearest'],row['truth'],int(row['zero']),int(row['ties'])),'different physical reading')
                    y=row['outcome'];v=parse(row['delivered'])
                    if y=='YES':
                        t.require(len(v)==4 and t.probed(v,data['box'],D)[1]<=0,'delivery')
                        if m=='Switch':
                            bnd=gap(data['box'],v)
                            bound=bnd[1]+M//10 if bnd else ''
                    else:
                        t.require(not v and (y=='HOLD'or y==data['feasible']=='IMPOSSIBLE'),'strict')
                        if m=='Switch':bound=''
                yield [h['group'],h['id'],h['name'],j,a,b,words(data['nearest']),data['feasible'],l,u,bound,
                    data['zeros'],data['ties'],data['negative_zero'],hashlib.sha256(str(data['box']).encode()).hexdigest()]
        t.require(not fs.read()and next(source,None)is None,'extra')
def main():
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('group id name ordinal a b nearest truth eta_minus_tenth_lo eta_minus_tenth_hi switch_eta_hi zeros ties negative_zero box_hash'.split())
    for src in sys.argv[1:]:w.writerows(evaluate(Path(src)))
if __name__=='__main__':main()
