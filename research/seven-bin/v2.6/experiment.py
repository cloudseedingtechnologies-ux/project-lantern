"""One-shot research comparison. Rebuild all proposals and verify with two separate readers."""
import sys,json,csv,hashlib,random
from pathlib import Path
from math import comb
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anchors import Program,NAMES,BUDGETS,Q,need
import panel
from prior.rescue import Groups,decode,word
from checks import reread
from ref.judge import classify
def dot(h,w):
    return sum(i*j for i,j in zip(h,w) if i)
def gate(bank,T,trip):
    l,x,h=trip
    need(Q<=l<=x<=h<=3*Q,'triplet')
    # All costs charged as dense. Equal columns share work only in this offline emulation.
    weights,*vectors=zip(*(bank[::-1] if T<0 else bank))
    columns=Counter(vectors)
    c=[(x**b)<<(160*(6-b)) for b in range(7)]
    d=dot(weights,c)
    w={v:word(dot(v,c),d) for v in columns}
    z={v:decode(a) for v,a in w.items()}
    margins=[]
    for j in range(7):
        a=[sum(comb(b,s)*comb(6-b,j-s)*l**(b-s)*h**s for s in range(max(0,j+b-6),min(j,b)+1))<<(160*(6-b)) for b in range(7)]
        d=dot(weights,a)
        need(d>0 and d.bit_length()<=1134 and max(a).bit_length()<=974,'gate width')
        rhs=lhs=0
        for v,n in columns.items():
            y=dot(v,a);rhs+=n*y*y;lhs+=n*(d*z[v]-y)**2
        need(max(rhs,100*lhs).bit_length()<=2549,'sum width')
        margins.append(rhs-100*lhs)
    return tuple(w[x] for x in vectors),tuple(margins)
def pack(w):
    return ''.join('%04x'%x for x in w)
def digest(m):
    return hashlib.sha256(b''.join(x.to_bytes(320,'big',signed=True) for x in m)).hexdigest()
def program_list(b,variant):
    if variant=='main':return [Program(b,n) for n in NAMES]
    import extension
    return extension.programs(b,variant)
def job(B,out,variant='main'):
    progs=program_list(B,variant)
    names=[p.name for p in progs]
    with out.open('x',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('i family case key feasible nearest'.split()+[n+'_'+k for n in names for k in 'route slots lo mid hi words margins_sha pass exact ppq'.split()])
        totals=Counter()
        for i,(fam,detail,t,rows,key) in enumerate(panel.cases()):
            group=Groups()
            for row in rows:group.append(row)
            bank=group.get()
            # Freeze ALL choices for this request before accessing the referee.
            predictions=[]
            for p in progs:
                trip,route,spent=p.bracket(t)
                need(spent<=B,'front')
                raw,margins=gate(bank,t,trip)
                predictions.append((trip,route,spent,raw,margins))
            judge=classify(rows,t)
            line=[i,fam,detail,key,int(judge.feasible),pack(judge.nearest)]
            for name,(trip,route,spent,raw,margins) in zip(names,predictions):
                passed=min(margins)>=0
                words2,other=reread.reread(rows,t,trip)
                need((raw,margins)==(words2,other),'cross-reader mismatch')
                status,bound=judge.evaluate(raw)
                need(status!='unknown' and (not passed or status=='good' and judge.feasible),'reference discrepancy')
                line.extend([route,spent,*trip,pack(raw),digest(margins),int(passed),status,bound])
                if fam!='legacy':totals[name]+=passed
            w.writerow(line)
            if i%1000==0:print(i,flush=True)
    print(B,i+1,dict(totals),flush=True)
if __name__=='__main__':job(int(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
