"""See PRESSURE.md. Targeted signed physical controls. Preserve every failure."""
from pathlib import Path
import json,sys,gzip,runpy,random
from collections import Counter
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(HERE),str(BASE/'post'),str(BASE/'scripts'),str(BASE/'example')]
import audit,algebra,centered,single,split,cancellation,square,directed
from audit import digest,js,need
image=single.provision()
maps=audit.tables()
make=runpy.run_path(str(BASE/'challenge3/blind.py'))
class Still:
    def shuffle(self,r):pass
    def sign(self):return 1
def source():
    cases=[r for r in map(json.loads,gzip.open(BASE/'stress/pairs.jsonl.gz')) if r['rank']==2 and r['turn']]
    need(len(cases)==1,'source')
    r=cases[0]
    key='648429bde866b323ed49a01cc2fb5fecbdaf5ed59a2ab52bb2259abcfb3c5fc9'
    need(key==r['key']==digest(js([r['T'],sorted(r['rows'])])),'source id')
    d,n,z=audit.unpack(r['T'],r['rows'],'0001'+'0000'*63)
    need(all(not any(row) for row in n[4:]),'rest')
    return d,n[:4]
def generate(d,parts,m,mix):
    x,u,p,q=parts
    if mix:
        need(all(v%2==0 for v in u) and 3<=m<=61,'rotation')
        a=[v//2 for v in u];b=[-v for v in a]
        v=[x,[c-z for c,z in zip(a,p)],b,b,[c-z for c,z in zip(b,p)],q]+[p]*(m-3)
    else:
        v=[x,u,q]+[p]*(m-1)
    need(len(v)<=64,'lanes')
    v=v+[[0]*7]*(64-len(v))
    # Each pair uses the very same signed permutation, row shuffle seed, and tick.
    r=random.Random(137229+m)
    perm=list(range(64));r.shuffle(perm)
    signs=[1-2*r.randrange(2) for _ in perm]
    t=(1 if m%2 else -1)<<17
    v=[[s*y for y in v[k]] for k,s in zip(perm,signs)]
    words=[(1 if s>0 else 32769) if j==0 else 0 for j,s in zip(perm,signs)]
    code=''.join('%04x'%w for w in words)
    rows=make['pack'](t,d,v,Still())
    r.shuffle(rows)
    need(sum(c for a,j,w,c in rows)<=65536,'token capacity')
    return t,rows,code
def run(t,rows,code,m,mix,parts):
    key=digest(js([t,sorted(rows)]))
    d,n,z=audit.unpack(t,rows,code)
    bank=tuple((a,*v) for a,v in zip(d,zip(*n)))
    if t<0:bank=bank[::-1]
    f=audit.margin(d,n,z)
    p,q=parts[2:]
    need(f==[-99*((m-1)*a+b) for a,b in zip(algebra.product(p,p),algebra.product(q,q))],'known margin')
    truth=audit.record(key,t,rows,code,maps)
    need(truth[3] in ('NO','OPEN') and truth[4:6]==[True,0],'nearest and no false YES')
    # Preserve any algebraic gap. The exact independently checked identity above
    # has nonnegative weights and q has a strict nonzero sign at this tick.
    direct=audit.certify(q,abs(t))
    need(direct[0] in (1,-1),'positive sum of squares')
    words,ties,result,_,_=directed.solve(t,rows)
    need(words==code and not ties and result=='impossible_for_vector','second proof')
    exact=centered.decide(bank,t,image)
    alt=single.decide(bank,t,image,maps)
    packed=split.decide(bank,t,image,maps)
    for z in [exact,alt,packed]:
        need(''.join('%04x'%s for s in z[0])==code and list(z[6])==f and z[3],'actual words, margin, nearest')
    need(alt[:1]==packed[:1] and alt[2:8]==packed[2:8] and alt[9:]==packed[9:],'unchanged fields')
    selected=[i for i,row in enumerate(n) if not alt[0][i] and any(2*abs(v)>x for x,v in zip(d,row))]
    diag=[sum(c) for c in zip(*(algebra.product(n[i],n[i]) for i in selected))]
    matched=bool(selected and f==[-99*x for x in diag])
    need(packed[1]==('NO' if matched else alt[1]),'direct witness vs packed')
    out=dict(centered=exact[1],single=alt[1],square=square.complete(alt,t)[0],
         capped=cancellation.complete(alt,t,bank)[0],split=packed[1])
    need(set(out.values())<={'NO','HOLD'},'false YES')
    return dict(key=key,m=m,mixed=mix,t=t,groups=len(rows),tokens=sum(c for _,_,_,c in rows),words=code,
        margin=digest(js(f)),selected=selected,identity=matched,decision=out,proof=truth[6],
        offline_unsplit=truth[3],factor=direct,
        packed_rule=packed[8],record=digest(js(packed)))
def negative():
    # Crossing in one lane, still strictly inside the tolerance in the full vector.
    t=1;rows=[[0,0,[2,1]+[0]*62,1],[0,1,[2,32769]+[0]*62,1]]
    good='0002'+'0000'*63
    code,ties,v,_,_=directed.solve(t,rows)
    need(v=='strict' and code==good,'positive control')
    d,n,z=audit.unpack(t,rows,code)
    bank=tuple((x,*q) for x,q in zip(d,zip(*n)))
    f=audit.margin(d,n,z)
    r=split.decide(bank,t,image,maps)
    need(r[1]=='YES' and tuple(z)==r[0] and any(2*abs(v)>b for v,b in zip(n[1],d)),'crossing')
    need(cancellation.witness(bank,t,r[0],f,True) is None,'false identity')
    # Equality in 64 coordinates, direct construction using rational half-integers.
    mids=[7]*2+[9]*30+[11]*32
    rows=[[0,0,[v//2 for v in mids],1],[0,0,[v//2+1 for v in mids],1]]
    code,ties,v,_,_=directed.solve(1,rows)
    need(ties==64 and v=='equality','threshold')
    d,n,z=audit.unpack(1,rows,code)
    eq=split.decide(tuple((x,*q) for x,q in zip(d,zip(*n))),1,image,maps)
    need(eq[1]=='YES' and eq[0]==tuple(z) and not any(eq[6]),'equal accepted')
    return ['strict YES with crossing','64 ties at nonzero exact equality']
def main():
    data=[];failed=[];d,parts=source()
    stats={};ids=set()
    for mix in (False,True):
        tested=[]
        for m in range(3 if mix else 2,62 if mix else 63):
            try:t,rows,code=generate(d,parts,m,mix)
            except ValueError as e:
                failed.append([m,mix,str(e)])
                continue
            r=run(t,rows,code,m,mix,parts)
            need(r['key'] not in ids,'duplicate')
            ids.add(r['key'])
            if not mix and m==2:
                k=r['key']
                d0,n,z=audit.unpack(t,rows,code)
                b=tuple((a,*v) for a,v in zip(d0,zip(*n)))[::-1]
                f=audit.margin(d0,n,z)
                words=[32768-x if x<0 else x for x in z]
                need(cancellation.witness(b,t,words,f,True),'positive proof')
                need(cancellation.witness(b,t,words,f,False) is None,'without guard')
                f[-1]+=1
                need(cancellation.witness(b,t,words,f,True) is None,'altered upper coefficient')
            tested.append(r)
        stats[str(mix)]=dict(attempts=59 if mix else 61,valid=len(tested),
             identity=sum(x['identity'] for x in tested),unsplit=Counter(x['offline_unsplit'] for x in tested),
             counts={k:Counter(x['decision'][k] for x in tested) for k in ('centered','single','square','capped','split')})
        data.extend(tested)
    sides={(r['m'],r['mixed']):r for r in data}
    matched=0
    for m in range(3,62):
        if (m,True) in sides and (m,False) in sides:
            a,b=sides[m,True],sides[m,False]
            need(all(a[k]==b[k] for k in ('margin','words','t')),'same polynomial and proposal')
            matched+=1
    print(json.dumps(dict(summary=stats,matched=matched,failed=failed,records=data,controls=negative(),
        inputs='Twins rank 2, turned. Multiplicity and mixing. Uses standard random.Random(137229+m).'),
        sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
