"""Separate EE3.1 cost and schedule audit, using the frozen input generator only.
The gate's event prices are observations. This program does not execute a tariff,
a candidate, a packet decoder or a numerical referee from the production run.
"""
import csv, gzip, hashlib, itertools, json, math, runpy, struct
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
Q=tuple(q for q in range(-16,17) if q)
B,E='Branch102','EagerReuse'
SIZES=(1,2,4,8,16,32)
INIT=1316
PRICE=dict(Add=1,Sub=1,USub=1,Mult=2,FloorDiv=8,RShift=1,LShift=1,BitAnd=1,
           abs=1,min=1,max=1,bit_length=1,Compare=1,isqrt=64,rom=4,wide=2)

def need(ok,*where):
    if not ok:raise ValueError(where)

def table(path,key):
    with (ROOT/path).open(newline='') as f:
        out={}
        for r in csv.DictReader(f):
            k=key(r)
            if k is not None:
                need(k not in out,'duplicate',path,k)
                out[k]=r
        return out

def eq(row,**expected):
    for field,v in expected.items():
        need(row[field]==str(v),row.get('name'),row.get('q'),field,row[field],v)

# Rigorous Q250 exponential floors computed independently by a single Taylor
# polynomial and reciprocal. For 0<=x<=4 the tail is at most 2*4^161/161!.
FAC=math.factorial(160)
COEFS=tuple((FAC//math.factorial(i)) << (9*(160-i)) for i in range(160,-1,-1))
D=FAC<<1440
@lru_cache(maxsize=None)
def power(t):
    need(abs(t)<=2048 and 2*4**161*(1<<320)<math.factorial(161),'exp domain')
    if not t:return 1<<250
    p=0
    for c in COEFS:p=p*abs(t)+c
    r=(p<<320)//D
    if t>0:a,b=r>>70,(r+2)>>70
    else:a,b=(1<<570)//(r+2),(1<<570)//r
    need(a==b and a>0,'exp floor',t)
    return a

def raw_costs(raw):
    """Reconstruct all Branch setup costs and Eager's deterministic prefix."""
    bins=defaultdict(lambda:[0]*5)
    for k,*v in struct.iter_unpack('<5h',raw):
        need(all(-128<=x<=128 for x in (k,*v)),'raw tick')
        for i,a in enumerate((1,*v)):bins[k][i]+=a
    need(sum(r[0] for r in bins.values())==2048,'raw count')
    ks=sorted(bins)
    J=len(ks)
    rows=[bins[k] for k in ks]
    ref=rows[0]
    group=30720+257
    mask=prop=checks=0
    for i in range(1,5):
        j=next((j for j,r in enumerate(rows) if r[i]),J)
        if j==J:mask|=1<<(i-1)
        checks+=257 if j==J else ks[j]+129
        group+=J+3 if j==J else j+1
        h=next((h for h,r in enumerate(rows) if r[i]*ref[0]!=ref[i]*r[0]),J)
        if h==J:prop|=1<<(i-1)
        group+=5*J+3 if h==J else 5*(h+1)
    def ancestors(k):
        if k>1:
            yield k
            yield from ancestors(k//2)
            yield from ancestors((k+1)//2)
    C=sum(len({a for k in ks if k*s>0 for a in ancestors(abs(k))}) for s in (-1,1))
    neg=sum(k<0 for k in ks)
    setup=group+J+neg+254+2*C
    used=6+3*C+(101*J+7)//8
    prefix=30720+checks+5+2*mask.bit_count()
    if mask!=15:
        K=len({abs(k) for k in ks}-{0})
        prefix+=64+96+32768+256-sum(k>0 for k in ks)+10*K+5+16*(32*K+10)+32*9
    marked=set()
    den=[]
    for q in Q:
        w=[power(k*q) for k in ks]
        d,*v=(sum(y*z for y,z in zip(w,col)) for col in zip(*rows))
        need(d>0,'Q250 denominator')
        den.append(d.bit_length())
        m=max(map(abs,v))
        if d<=m<<128:
            prefix+=3
            if m<<126<d<<4:marked.add(q)
    return dict(keys=J,neg=neg,terms=C,prop=prop,mask=mask,setup=setup,
                bytes_used=used,prefix=prefix,marked=marked,den=den)

def sources():
    key=lambda r:(r['raw'],r['method']) if r['method'] in (B,E) else None
    ds=table('desktop/setup.csv',key)
    dl=table('desktop/ledger.csv',lambda r:(*key(r),int(r['q'])) if key(r) else None)
    allrows=table('charges.csv',lambda r:(r['raw'],r['method'],int(r['q'])))
    src=runpy.run_path(str(ROOT/'ref/inputs.py'))['streams']()
    cases={}
    bits=[]
    for panel,name,raw,order in src:
        identity=hashlib.sha256(raw).hexdigest()
        need(tuple(sorted(order))==Q and name not in cases,'stream key',name)
        rec=raw_costs(raw)
        bits.extend(rec['den'])
        bills={}
        for m in (B,E):
            orig=ds.pop((identity,m)) if panel=='demand' else None
            seq={q:allrows.pop((identity,m,q)) for q in Q}
            bills[m]=seq
            first=seq[1]
            components={k:int(first[k]) for k in ('prefix','ordinary','marked','midpoint','signed')}
            if m==B:
                setup=rec['setup']
                need(sum(map(abs,components.values()))==0,'branch extra totals')
            else:
                setup=sum(components.values())
                need(min(components.values())>=0 and components['prefix']==rec['prefix'],'prefix debit',name)
                need(components['ordinary']==36*(32*(rec['mask']!=15)-len(rec['marked'])),'ordinary',name)
            if orig:
                eq(orig,name=name,setup=setup,init=INIT,reads=32,public=1328,
                   bytes_used=8192 if m==E else rec['bytes_used'],
                   **{k:rec[k] for k in ('keys','neg','terms','mask','prop')})
            for pos,q in enumerate(order,1):
                r=seq[q]
                wanted=dl.pop((identity,m,q)) if orig else None
                if wanted:
                    eq(wanted,name=name,position=pos,tries=r['attempts'],tree=r['packet'],result=r['result'],
                       **{k:r[k] for k in ('credits','pages','rom_bytes','stage','route')})
                active=m==B and rec['mask']!=15
                pages=(rec['bytes_used']+511)//512 if active else 1
                div=(9 if q in rec['marked'] else 5) if active else 0
                ops={k:int(r['op_'+k]) for k in PRICE}
                need(min(ops.values())>=0,'negative unit count')
                cost=sum(ops[k]*v for k,v in PRICE.items())
                probes=ops['rom']-active
                need(probes in (0,1) and int(r['old_bad'])<=probes,'diagnostic ROM',name,q)
                need((int(r['extra'])>0)==(r['result']=='IMPOSSIBLE'),'conditional charge')
                extra_pages=7*probes if m==E else 0
                need(0<int(r['total'])<=24576 and int(r['peak'])<=1023 and int(r['peak_mul'])<=511
                     and pages+extra_pages<=15,'single-call caps',name,q)
                eq(r,panel=panel,name=name,setup=setup,pages=pages,rom_bytes=83*active,
                   extra_pages=extra_pages,extra_rom=83*probes,total=cost,wide=ops['wide'],div=div,op_FloorDiv=div,
                   index_fee=rec['neg'] if m==B else 0,summary=8192 if m==E else rec['bytes_used'],
                   setup_rom=1328*int(m==E and rec['mask']!=15),**components)
                need(0<int(r['credits'])<=cost and cost==int(r['credits'])+int(r['extra']),'online',name,q)
                need(min(int(r[k]) for k in INC)>=0,'negative debit',name,q)
                if m==B:
                    need((r['stage']=='marked')==(q in rec['marked']) and
                         (r['stage']=='mask')==(not active),'branch stage',name,q)
        for q in Q:
            br,ea=bills[B][q],bills[E][q]
            need(all(br[k]==ea[k] for k in ('result','extra','extra_rom','old_bad')),'diagnostic mismatch')
        cases[name]=(panel,tuple(order),bills)
    need(not allrows and not ds and not dl,'extra receipts')
    need(Counter(p for p,_,_ in cases.values())=={'demand':64,'fresh':32},'panel size')
    return cases,dict(queries=len(bits),min_bits=min(bits),max_bits=max(bits))

def crossing(d):
    """d=Branch minus Eager. Prefix positions start at 1. Ties cannot win."""
    def first(xs):
        return next((h for h in xs),None)
    ahead=[i for i,v in enumerate(d,1) if v>0]
    sustained=first(i for i in ahead if min(d[i-1:])>0)
    prev=None
    changes=[]
    for i,v in enumerate(d,1):
        if v and prev is not None and (prev>0)!=(v>0):changes.append(i)
        if v:prev=v
    return dict(first_strict_Eager=first(ahead),sustained_strict_Eager=sustained,
                tied=[i for i,v in enumerate(d,1) if v==0],strict_leader_changes=changes)

def uncached(cases):
    per={}
    groups=defaultdict(list)
    for name,(panel,order,cc) in cases.items():
        # One seal per stream. Per-stream comparisons cancel process startup.
        curve={}
        for m in B,E:
            seq=cc[m]
            for k in ('credits','total'):
                curve[m+'_'+k]=list(itertools.accumulate(
                    (int(seq[q][k]) for q in order),initial=int(seq[1]['setup'])))[1:]
        d=[x-y for x,y in zip(curve[B+'_credits'],curve[E+'_credits'])]
        need(d==[x-y for x,y in zip(curve[B+'_total'],curve[E+'_total'])],'different premium')
        # With repeated identical queries and no cache, answer costs are
        # stationary. Solve the integer inequality strictly, so ties never win.
        gap=int(cc[E][1]['setup'])-int(cc[B][1]['setup'])
        rates={q:int(cc[B][q]['credits'])-int(cc[E][q]['credits']) for q in Q}
        need(min(rates.values())>0,'per-address debit gap',name)
        first=[max(1,gap//rates[q]+1) for q in Q]
        need(all(gap<h*rates[q] and (h==1 or gap>=(h-1)*rates[q])
                 for q,h in zip(Q,first)),'repeated crossover',name)
        per[name]=dict(panel=panel,branch_minus_eager=d,
                       uncached_repeat_first_strict_Eager_in_sorted_q_order=first,**crossing(d))
        groups[panel].append(curve)
        groups['all'].append(curve)
    cohorts={}
    for panel,group in groups.items():
        # One cold process start per arm, across the entire panel.
        totals={k:[INIT+sum(col) for col in zip(*(g[k] for g in group))] for k in group[0]}
        d=[x-y for x,y in zip(totals[B+'_credits'],totals[E+'_credits'])]
        if panel=='demand':
            need(totals[B+'_credits'][-1]==8788238 and totals[E+'_credits'][-1]==7709426,
                 'cold demand totals')
        cases_here=[r for r in per.values() if panel=='all' or r['panel']==panel]
        cohorts[panel]=dict(streams=len(group),prefixes=totals,branch_minus_eager=d,
            streams_Eager_ahead=[sum(r['branch_minus_eager'][i]>0 for r in cases_here) for i in range(32)],
            streams_tied=[sum(r['branch_minus_eager'][i]==0 for r in cases_here) for i in range(32)],
            **crossing(d))
    return dict(per_stream=per,cohorts=cohorts)

INC=('credits','extra','pages','rom_bytes','extra_pages','extra_rom','div','wide','attempts')
def schedules(cases):
    """Per-(case, order, method, size, policy) state. Handles interleaved traces."""
    arms={(m,b,p)for m in (B,E)for b in SIZES for p in ('lazy','fill')}
    orders=('draw','sorted','hot')
    expected={(name,m,b,p,o) for name in cases for m,b,p in arms for o in orders}
    totals=defaultdict(Counter)
    states={}
    with gzip.open(ROOT/'trace.csv.gz','rt',newline='') as f:
        for row in csv.DictReader(f):
            name,m,b,p,o=(row['name'], row['method'], int(row['b']), row['policy'],row['order'])
            t=(name,m,b,p,o)
            need(t in expected,'policy',t)
            panel,permutation,cc=cases[name]
            n,live,index=states.get(t,(0,set(),{}))
            n+=1
            need(n<=32,'extra position',t,n)
            q={'draw':permutation,'sorted':Q,'hot':permutation[:4]*8}[o][n-1]
            i=Q.index(q)//b
            fixed=76+3*(32//b)
            miss=q not in live
            charge=cc[m]
            todo=set()
            if miss:
                todo={q} if p=='lazy' else set(Q[b*i:b*(i+1)])-live
            parts={k:sum(int(charge[u][k]) for u in todo) for k in INC}
            before=fixed+sum(index.values())
            old=index.get(i,0)
            eq(row,panel=panel,n=n,q=q,miss=int(miss),fills=len(todo),block_read=old,
               bytes_before=before,**parts)
            write=int(row['block_write'])
            need((write>0 if miss else write==0),'block write',t,n)
            if miss:
                index[i]=write
                live.update(todo)
            after=fixed+sum(index.values())
            eq(row,used=len(live),bytes_after=after)
            states[t]=n,live,index
            cost=parts['credits']
            full=cost+parts['extra']
            dst=totals['/'.join((panel,m,o,str(b),p))]
            dst.update(parts)
            dst.update(calls=1,misses=int(miss),fills=len(todo),byte_reads=old,byte_writes=write,
                       over_cap=int(cost>24576),over_cap_with_extra=int(full>24576))
            if n==1:dst.update(setup=int(charge[q]['setup']),streams=1,
                               setup_rom=int(charge[q]['setup_rom']),raw_bytes=20480)
            if n==32:dst.update(final_bytes=after)
            dst['max_cache_bytes']=max(dst['max_cache_bytes'],before,after)
            dst['max_call']=max(dst['max_call'],cost)
            dst['max_call_with_extra']=max(dst['max_call_with_extra'],full)
            dst['max_pages_with_extra']=max(dst['max_pages_with_extra'],parts['pages']+parts['extra_pages'])
            dst['over_page_cap_with_extra']+=int(parts['pages']+parts['extra_pages']>15)
    need(set(states)==expected and all(n==32 for n,_,_ in states.values()),'coverage')
    for values in totals.values():
        calls=32*values['streams']
        need(values['calls']==calls,'denominator')
        values['cold']=INIT+values['setup']+values['credits']
        values['cold_with_extra']=values['cold']+values['extra']
        values['backing_read_bytes']=512*(values['pages']+values['extra_pages'])
        values['online_rom_bytes']=values['rom_bytes']+values['extra_rom']
    return totals

def main():
    cases,den=sources()
    curves=uncached(cases)
    accounting=schedules(cases)
    info=dict(streams=len(cases),denominators=den,queries_per_schedule=len(cases)*32,
       schedule_rows=sum(g['calls'] for g in accounting.values()),
       uncached=curves,schedules=accounting)
    print(json.dumps(info,sort_keys=True,indent=2))

if __name__=='__main__':main()
