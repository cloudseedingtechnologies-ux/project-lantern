"""All 32 signed addresses and 15 nonempty masks at the exact 1,884-byte bound.
The second computation forces the additional stage. It is not a routed result.
"""
import json,sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import WORDS, Q, TABLE, N, Truth, check, sha, rows, r, gate, cold, fee, CAP
from audit import inspect,actual_counts,MeterProbe,old,increment
check(sha((N/'lens_audit/lens_edge.py').read_bytes())==
      '8e4e7837fcc2469dfd563f88f16f38dbe4d4c63a663a9d345bdd00da7ab37ece','factors')
from lens_edge import FACTORS

# Ascending |q|. Development selections among centered finite differences.
SELECT=(17,19,21,23,25,26,28,29,30,31,33,34,35,36,37,39)
def generate(q,mask):
    p=[1]
    for d in FACTORS[:SELECT[abs(q)-1]]:
        p=[x-y for x,y in zip([0]*d+p,p+[0]*d)]
    start=(257-len(p))//2
    out=bytearray()
    for j in range(257):
        n=16 if abs(j-128)<=42 else 4
        tick=p[j-start] if start<=j<start+len(p) else 0
        a,b=divmod(tick,n)
        for pos in range(n):
            v=a+(pos<b)
            check(abs(v)<=128,'range')
            out+=WORDS.pack(j-128 if q>0 else 128-j,*(0 if mask>>i&1 else v*(-1)**i for i in range(4)))
    return bytes(out)

def forced(data,bins,mask,q,truth):
    m=MeterProbe(CAP,TABLE)
    m.stats=Counter()
    m.keys=[]
    exec(r.CODE,m.fn.__dict__)
    values=r.unpack(data[512:2560],m.op)
    check(values==bins,'tails')
    j=m.op('abs',q)
    if m.op('Lt',q,0):values.reverse()
    m.tick('rom')
    at=65280+83*(j-1)
    step=int.from_bytes(TABLE[at:at+83],'little')
    got=r.arithmetic(values,step,mask,m.op)
    exact,counts=cold(bins,q,mask)
    check(step==increment(j) and got==exact,'center')
    check(counts==Counter(m.t) and m.cost==fee(counts),'prefix arithmetic')
    start=m.cost
    words,state,yes,no=gate((got,498,2,mask))
    test,ok,terms=m.fn.positive(got,498,2,mask)
    good='YES' if ok else 'IMPOSSIBLE' if m.fn.negative(terms,498,2) else 'HOLD'
    check(test==tuple(words) and good==state,'proposal')
    check(state=='HOLD' or truth.feasible==(state=='YES'),'outcome')
    if ok:check(truth.passes(words),'actual words')
    truth.normalized(dict(centers=got,fraction=498,radius=2,mask=mask,words=test,ok=ok))
    check(m.cost==fee(counts+yes+no) and Counter(m.t)==counts+yes+no and m.cost<=18710,'gate debit')
    return dict(prefix=start,with_gate=m.cost,verdict=state,peaks=dict(m.stats))

def run():
    sample=[]
    peak=Counter()
    natural=Counter()
    forced_votes=Counter()
    for q in Q:
        for mask in range(15):
            raw=generate(q,mask)
            b=rows(raw)
            g={i-128:r0 for i,r0 in enumerate(b)}
            pred=Truth(g,q)
            check(len(g)==257 and Counter(x[0] for x in b)==Counter({4:172,16:85}),'occupancy')
            data=r.build(raw,TABLE)
            check((data[2]&15)==mask and int.from_bytes(data[3:7],'little')>>Q.index(q)&1,'physical mark')
            check(data[512:]==(r.tail(sorted(g.items()))).ljust(15360,bytes(1)) and
                  len(r.tail(sorted(g.items())))==1884,'wire')
            answer=r.read(data,TABLE,q)
            inspect(data,q,answer)
            actual_counts(data,b,q,answer,pred)
            natural[answer['outcome']]+=1
            obs=forced(data,b,mask,q,pred)
            forced_votes[obs['verdict']]+=1
            for k,v in dict(prefix=obs['prefix'],with_gate=obs['with_gate'],**obs['peaks']).items():
                peak[k]=max(peak[k],v)
            sample.append(dict(q=q,mask=mask,sha256=sha(raw),forced=obs,
                               actual=answer['outcome'],visits=len(answer['visits'])))
    check(len(sample)==len({x['sha256']for x in sample})==480,'unique wires')
    return dict(status='PASS',marked=len(sample),tail_bytes=1884,natural=natural,forced=forced_votes,
                visits=dict(Counter(r['visits'] for r in sample)),forced_stage_max=peak,cases=sample)

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,separators=(',',':')))
