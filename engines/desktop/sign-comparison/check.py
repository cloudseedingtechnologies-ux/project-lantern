"""Post-E attribution study. Use the original extracted Seven Bins v1.0.0 as the argument.
No generators, writes, model, or network. Only baseline predictions use the locked reader.
Other degree and shift combinations are independent sign diagnostics on 47 proposals.
"""
from pathlib import Path
from collections import Counter
import hashlib, json, lzma, sys

HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
P=BASE/'evidence/fifth'
def need(x,msg):
    if not x:
        raise ValueError(msg)
def digest(b):
    return hashlib.sha256(b).hexdigest()
def read(p):
    return json.loads(p.read_bytes())
def check(manifest,where):
    for s in manifest.read_text().splitlines():
        key,name=s.split("  ",1)
        obj=(HERE/name[9:]) if name.startswith("ablation/") else (where/name)
        need(digest(obj.read_bytes())==key,name)
need(digest((BASE/'SHA256SUMS').read_bytes())=='31835e96eb9ed44f665c82953f0bfaf1b3e7837d137623029978fdcd5166ed8d','base release pin')
check(BASE/'SHA256SUMS',BASE)
check(HERE/'LOCK',BASE)
sys.path[:0]=[str(BASE/'scripts'),str(BASE/'post')]
import trial,expanded,centered,series
ledger=read(P/'ledger.json')
def rows(name):
    h=hashlib.sha256()
    with lzma.open(P/(name+'.jsonl.xz'),'rb') as src:
        for row in src:
            h.update(row)
            yield json.loads(row)
    need(h.hexdigest()==ledger[name+'.jsonl']['sha256'],name)
def units(w):
    n=w&32767
    need(0<=w<=65535 and n<=0x3f80,'range')
    z=n if n<128 else ((n&127)|128)<<((n>>7)-1)
    return -z if w>>15 else z
def margin(bank,t,words):
    # Direct physical dot products, separate from packed Gram evaluation.
    z=list(map(units,words))
    coeff=[0]*13
    u=bank if t>=0 else bank[::-1]
    for i,x in enumerate(u):
        for j,y in enumerate(u):
            coeff[i+j]+=sum(a*b-100*(a-x[0]*c)*(b-y[0]*c)
                            for a,b,c in zip(x[1:],y[1:],z,strict=True))
    return coeff
def sign(y,r):
    return int(y>r)-int(y < -r)
def floorlog_ratio(x,y):
    need(x>0 and y>0,'nonzero margin ratio')
    b=x.bit_length()-y.bit_length()
    return b-int((x<<max(0,-b)) < (y<<max(0,b)))
def moment_orders(f,a,k,origin,orders):
    # No saturation in this independent calculation. Only the final Taylor sum
    # and its certified remainder are compared. Count even a losing vote.
    phi=sum(map(abs,f))
    ell=((12-origin)*a).bit_length()
    need(a>0 and phi and phi<1<<601 and 64<=k<=149 and ell<=42,'parameters')
    p=list(f)
    strides=[(i-origin)*a for i in range(13)]
    q=sum(f)
    out={}
    for r in range(1,max(orders)+1):
        p=[x*y for x,y in zip(p,strides)]
        q=((q*r)<<k)+sum(p)
        if r in orders:
            # Loose charge uses outer node 12 even in the centered representation.
            y=q<<k
            shift=r.bit_length()-1
            bound=phi<<((r+1)*ell-shift)
            loose=phi<<((r+1)*(12*a).bit_length()-shift)
            cap=1<<2250
            x=max(-cap,min(cap,q))
            vote=sign(y,bound)
            fits=(r*ell<=1640 and r<=(168 if origin else 85))
            if fits:
                need(vote==sign(x<<k,bound) and bound.bit_length()<2314,'clip')
            out[r]=dict(vote=vote,looser=sign(y,loose),degree=r,ell=ell,
                       floor_log2_clearance=floorlog_ratio(abs(y),bound) if y else None,
                       schedule_ok=fits)
    return out

def analyze(bank,t,original,other,repr0,g):
    small=centered.route(t)
    need(small and series.route(t) is None and expanded.route(t)==small,'reduced route')
    a,k=small
    need(repr0[0]==original[0]==other[0] and other[1]=='YES' and
         original[1]=='HOLD' and other[8]=='series','recovery')
    words=tuple(g['words'])
    need(trial.words(words)==other[0] and g['feasible'] and not g['equality'],'truth')
    f=margin(bank,t,words)
    need(trial.sha(trial.js(f))==repr0[6]==other[6],'same exact polynomial')
    ell=(12*a).bit_length()
    m=80 if ell<=20 else 64 if ell<=25 else 48 if ell<=34 else 40
    tight=min(85,1640//ell)
    center=centered.ORDERS[(6*a).bit_length()]
    need(center==min(168,2*(820//(ell-1))),"degree")
    comparison={}
    for origin in (0,6):
        choices={m,tight,center}
        rec=moment_orders(f,a,k,origin,choices)
        name='six' if origin else 'zero'
        for key,r in [('expanded',m),('direct_cap',tight),('paired',center)]:
            v=rec[r]
            need(v["vote"]>=0 and v["looser"]>=0,'contradiction')
            comparison[name+'_'+key]=v
    need(comparison['zero_expanded']['vote']==expanded.certificate(f,a,k)[-1],'expanded crosscheck')
    need(comparison['six_paired']['vote']==centered.certificate(f,a,k)[-1]==1,'centered crosscheck')
    return dict(a=a,k=k,margin_sha256=other[6],votes=comparison)
def run():
    image=(BASE/'scripts/series.bin').read_bytes()
    need(image==series.provision()==expanded.provision()==centered.provision(),'image')
    paired={k:Counter() for k in ('wide','series','centered')}
    selected=read(BASE/'example/directed.json')['fifth']['gap_exponents']
    focus={}
    totals=Counter()
    for (key,family,i,t,data,o),(kk,arms),(kt,ot,g) in zip(rows('inputs'),rows('raw'),rows('truth'),strict=True):
        bank=trial.stream.build(data)
        need(key==kk==kt==trial.key(t,data) and o==ot==trial.oriented(t,bank),'identity')
        x=expanded.decide(bank,t,image)
        code=trial.words(x[0])
        expected='YES' if g['feasible'] else 'NO'
        need(x[1] in (expected,'HOLD') and list(x[0])==g['words'],'outcome or words')
        totals[x[1]]+=1
        for name,c in paired.items():
            c[arms[name][1]+'_'+x[1]]+=1
        if arms['series'][1]=='HOLD':
            need(key in selected and key not in focus,'match gains')
            result=[code,x[1],None,None,None,None,trial.sha(trial.js(x[6]))]
            row=analyze(bank,t,arms['series'],arms['centered'],result,g)
            focus[key]=dict(**row,tick=t,expanded=x[1],rule=x[8],gap_exponent=selected[key],family=family,serial=i)
    need(len(focus)==len(selected)==47 and sum(totals.values())==768,'count')
    diag={}
    for name in next(iter(focus.values()))['votes']:
        v=[r['votes'][name] for r in focus.values()]
        diag[name]=dict(strict_yes=sum(r['vote'] for r in v),
                        with_outer_12_charge=sum(r['looser'] for r in v),
                        within_schedule=sum(r['schedule_ok'] for r in v),
                        min_degree=min(r['degree'] for r in v),
                        max_degree=max(r['degree'] for r in v))
    return dict(scope='Post-E diagnostics, no new draw. Only expanded is replayed end to end.',
        expanded=totals,comparisons_to_expanded=paired,all_768_expanded_proposals_nearest=True,
        gains_by_family={fam:Counter(r['expanded'] for r in focus.values() if r['family']==fam)
                         for fam in sorted(set(r['family'] for r in focus.values()))},
        signs=diag,focus=focus)
if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
