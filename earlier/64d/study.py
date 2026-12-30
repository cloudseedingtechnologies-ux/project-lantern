"""Sequential read simulation. Each decision receives only the revealed prefix.
The full-reference audit runs after all online decisions for one group.
"""
import sys,csv,json
from pathlib import Path
from geometry import choose, risk, S
from fixtures import load
from intervals import bfcodes, getw, seal, decode, visible, contrib, exactpage, divide, ONE

def check(ok,why):
    if not ok:raise ArithmeticError(why)
def distance(b):
    return sum((h-l)**2 for l,h in b)
def metrics(z,truth):
    numer=sum(max(abs(x-l),abs(x-h))**2 for x,(l,h) in zip(z,truth))
    denom=sum((0 if l<=0<=h else min(abs(l),abs(h)))**2 for l,h in truth)
    return (numer/denom)**.5 if denom else (0 if not numer else float('inf'))
def calc(split,g,name,K,V,queries,extrema):
    T=len(V)
    check(T>=516 and len(K)==T,'sequence length')
    k=[list(map(decode,r)) for r in bfcodes(K)]
    words=bfcodes(V)
    weights=[getw(k,q) for q in queries]
    nh=len(weights)
    met=[]; store=[]
    for p in range(4):
        md,src=seal(words[4+128*p:132+128*p],extrema)
        met.append(md); store.append(src)
    hot=[list(map(decode,w)) for w in words[:4]+words[516:]]
    base=[exactpage(hot,lo[:4]+lo[516:],hi[:4]+hi[516:]) for lo,hi in weights]
    norms=[(sum(lo),sum(hi)) for lo,hi in weights]
    pages=[[None]*4 for _ in weights]
    steps=[0]*4
    def update(p):
        h=steps[p]*4
        prefix=[[i>>(16-h) for i in r] for r in store[p]] if h else None
        vis=visible(met[p],h,prefix)
        for j,(lo,hi) in enumerate(weights):
            sl=slice(4+p*128,132+p*128)
            pages[j][p]=contrib(vis,met[p][2],lo[sl],hi[sl])
    for p in range(4):update(p)
    caps=[3 if md[1] is not None else 4 for md in met]
    trace=[]
    while True:
        boxes=[divide([base[i]]+pages[i],*norms[i]) for i in range(nh)]
        trace.append((tuple(steps),boxes))
        if steps==caps:break
        def priority(p):
            return max((distance(pages[i][p])*ONE**2)//norms[i][0]**2 for i in range(nh))
        p=max((i for i in range(4) if steps[i]<caps[i]),key=priority)
        steps[p]+=1
        update(p)
    # Only the current box is provided during the decision, no future values.
    # All stages evaluated to support paired counterfactual comparisons.
    records=[]; decisions=[]
    for t in (5,10,15):
        first={}
        for st,boxes in trace:
            results=[choose(b,t,100) for b in boxes]
            for j,((zs,flags),box) in enumerate(zip(results,boxes)):
                # Uniform d*c with no casting. Equivalent to the ball test
                # for the circumscribed ball of this coordinate box.
                ball=10000*distance(box)<=t*t*sum((h+l)**2 for l,h in box)
                check(not ball or flags['real'],'ball dominance')
                flags['ball_real']=ball
                records.append((dict(split=split,group=g,label=name,extrema=int(extrema),
                      heads=nh,head=j,tau_pct=t,blocks=sum(st),levels='_'.join(str(4*x) for x in st),
                      **{k:int(f) for k,f in flags.items()}),box,zs))
            for arm in results[0][1]:
                if arm not in first and all(flags[arm] for _,flags in results):
                    first[arm]=sum(st)
        decisions.append(dict(split=split,group=g,label=name,extrema=int(extrema),
                     heads=nh,tau_pct=t,full=sum(caps),**{method:first.get(method,'FAIL')
                     for method in ('mid','global','adapt','real','ball_real')}))
    # Every true output is enclosed independently of prefix decisions.
    full=[list(map(decode,r)) for r in words]
    truth=[divide([exactpage(full,lo,hi)],*norms[i]) for i,(lo,hi) in enumerate(weights)]
    audits=[]
    for r,box,zs in records:
        exact=truth[r['head']]
        check(all(l<=a<=b<=h for (l,h),(a,b) in zip(box,exact)),'truth box enclosure')
        for arm,z in zs.items():
            ok=risk(z,exact,r['tau_pct']**2,10000)<=0
            check(not r[arm] or ok,'false certificate')
            r[arm+'_error_upper_display']=format(metrics(z,exact),'.9g')
        if r['adapt'] and not r['global']:
            audits.append(dict(**r,box=box,z_adapt=zs['adapt'],z_global=zs['global']))
    return decisions,[r[0] for r in records],audits

def main(src,dest):
    dest.mkdir(exist_ok=False,parents=True)
    records=[]; rows=[]; examples=[]
    for split,ds in zip(['archive','secondary'],load(src)):
        for g,(label,k,v,q) in enumerate(ds):
            for wide in (False,True):
                a,b,c=calc(split,g,label,k,v,q,wide)
                records.extend(a);rows.extend(b);examples.extend(c)
            print(split,g,len(q),a[1],flush=True)
    for data,title in ((records,'groups'),(rows,'decisions')):
        with open(dest/(title+'.csv'),'x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n')
            w.writeheader();w.writerows(data)
    (dest/'rescues.json').write_text(json.dumps(examples,sort_keys=True,indent=1)+'\n')
    for mode in (0,1):
        for scenario in ('archive','secondary','all'):
            items=[x for x in records if x['extrema']==mode and x['split'] in (scenario,'archive' if scenario=='all' else scenario,'secondary' if scenario=='all' else scenario)]
            print(mode,scenario,{key:sum(x[key] for x in items) for key in ['mid','global','adapt','real','ball_real','full']})
    print('rescued',len(examples))
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
