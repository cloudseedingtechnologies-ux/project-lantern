"""Post-run receipt reader, symbolic cost certificates and separated loss witness."""
import csv,sys,gzip,json,statistics,time
from pathlib import Path
from collections import Counter
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import run as R, edge_run, fresh
need=R.need; M=R.M
def rows(p):return list(csv.DictReader(p.open()))
def total(L,k):return sum(int(x[k]) for x in L)
def minimum(n,r,j,k):
    # n raw terms, r avoided products, j active jobs before merging, k after
    if k>=10: jobs=6*(j-k)
    elif j<10:jobs=11*(j-k)
    else:jobs=6*j+15-11*k
    return 26*r+jobs-(n-1)
def sharp():
    L=[]
    for x in (-60,0,1,40):
        for y in range(-128,128):
            L.extend((60 if x==40 and y in (70,71) else x,y,c*int(x==0 and 0<=y<=26),
                     c*int(x==1 and y==-1),0,0) for c in (0,1))
    w=fresh.pack(L);st,meta=M.build(w);v={m:R.A.query(st,1,1,mode=m) for m in R.modes}
    t=R.J.evaluate(R.J.parse(w),1,1,list(v.values()))
    need(all(R.sign(y)==('YES',t['nearest'],0) for y in v.values()))
    c=v['adaptive']
    need(c['hits']==1 and c['terms']==32 and c['v']-v['split']['v']==5 and minimum(32,1,32,32)==-5)
    return dict(scope='constructed after scoring, never pooled',query=[1,1],meta=meta,results=v,reference=t)
def verify_ledger(dirpath):
    recs=R.codec.decode((dirpath/'ledger.msc').read_bytes(),(dirpath/'ledger.pin').read_bytes())
    ev=gzip.decompress((dirpath/'proofs.jsonl.gz').read_bytes()).splitlines()
    rs=rows(dirpath/'decisions.csv')
    need(len(rs)==1152)
    for row,r,b in zip(rs,recs,ev,strict=True):
        e=json.loads(b);z=e['reader']
        need(row['proof']==r['proof']==R.h(b))
        for k in ('wire','policy','packet','a','b'):need(e[k]==r[k])
        for k in R.keys[:6]:need(z[k]==r[k] and str(z[k])==row['adaptive_'+k])
        for k in ('a','b','index','id','family','wire'):need(str(e[k])==row[k])
        need(row['truth']==e['reference']['truth']==z['y'])
        need(z['words']==(row['nearest'] if z['y']=='YES' else '') and not z['risk'])
        need(all(row['frozen_'+k]==row['adaptive_'+k] for k in ['words','y','risk','reads','visits']))
    return rs
def run(root,dest):
    R.freeze();R.cfg();dest.mkdir()
    fh=root/'history'
    with gzip.open(fh/'prior.csv.gz','rt') as f:prior=list(csv.DictReader(f))
    need(len(prior)==6656 and all(all(x['prior' if k=='y' else 'prior_'+k]==x[k] for k in ('y','risk','words')) and int(x['prior_v'])>=int(x['v']) for x in prior))
    prev={x['wire'] for x in prior};details=[];summary={};family=[]
    for panel in ['new','edge']:
        d=root/panel
        gen=R.I.cases if panel=='new' else edge_run.extra
        seed=(K/('seed.txt' if panel=='new' else 'extra-seed.txt')).read_text().strip()
        tab=verify_ledger(d)
        bills=rows(d/'preparation.csv')
        bills_by_id={t['id']:t for t in bills}
        meta=json.loads((d/'summary.json').read_text())
        tags={};cover=set()
        for sid,f,w,queries in gen(seed):
            st,head=M.build(w)
            need(head['packet']==bills_by_id[sid]['packet'] and head['wire'] not in prev)
            prev.add(head['wire'])
            cover.update((head['wire'],a,b) for a,b in queries)
            if st[0]=='Mosaic':
                delta=M.unpack_plan(st[1])[1]
                need(all(any(t[2:]) for t in delta))
                tags[sid]=delta
        need(len(cover)==len(tab)==1152)
        bykey={};flips=0;proofs=0;minima=[]
        for t in tab:
            a,b=int(t['a']),int(t['b']);n=int(t['terms'])
            cover.remove((t['wire'],a,b))
            if t['family']=='edge':
                suffix=t['id'].split('-ms')
                key=suffix[0],int(suffix[1])//2,a,b
                if key in bykey:
                    y=bykey[key]
                    flips+=int(y['nearest']==t['nearest'] and y['truth']!=t['truth'])
                else:bykey[key]=t
            if not n:continue
            h=int(t['hits']);c=int(t['cancelled']);k=int(t['jobs'])
            delta=tags[t['id']];j=sum(bool(x) for z in delta for x in z[2:])
            groups={}
            for u,v,*z in delta:
                ix=u*a+v*b
                groups[ix]=[a0+b0 for a0,b0 in zip(groups.get(ix,[0]*5),z)]
            need(n==len(delta) and h==n-len(groups) and c==sum(not any(z) for z in groups.values()))
            need(k==sum(bool(x) for z in groups.values() for x in z) and k<=j and min(n,j)>=1)
            need(t['split_y']==t['adaptive_y']!='HOLD')
            floor=minimum(n,h+c,j,k)
            gain=int(t['split_v'])-int(t['adaptive_v'])
            need(gain>=floor and (h or gain==floor==1-n))
            if h:
                proofs+=int(floor>0);minima.append(floor)
                if h+c>=2:need(floor>0)
            details.append(dict(panel=panel,id=t['id'],wire=t['wire'],a=a,b=b,terms=n,hits=h,dead=c,before=j,after=k,
                                lower_bound=floor,observed_gain=gain))
        def matches(ts,m):
            Z=[int(t[m+'_v'])-int(t['adaptive_v']) for t in ts]
            return dict(n=len(ts),saved=sum(Z),win=sum(y>0 for y in Z),tie=Z.count(0),loss=sum(y<0 for y in Z),
                        low=min(Z),high=max(Z))
        hit=[t for t in tab if int(t['hits'])];miss=[t for t in tab if not int(t['hits']) and int(t['terms'])]
        setup=sum(total(bills,k) for k in ('bank','setup'))
        arms={}
        for m in R.modes:
            V=total(tab,m+'_v')
            arms[m]=dict(query=V,cold=V+setup,reads=total(tab,m+'_reads')+total(bills,'prep_reads'),**matches(tab,m))
        times=rows(d/'clock.csv')
        for f in sorted(set(t['family'] for t in tab)):
            ts=[t for t in tab if t['family']==f]
            family.append(dict(panel=panel,family=f,queries=len(ts),yes=sum(t['truth']=='YES' for t in ts),hits=sum(int(t['hits'])>0 for t in ts),
                       **{m:total(ts,m+'_v') for m in R.modes},saving=matches(ts,'frozen')['saved'],vs_split=matches(ts,'split')['saved']))
        summary[panel]=dict(arms=arms,hit=matches(hit,'split'),miss=matches(miss,'split'),certified_gain=proofs,
            min_floor=min(minima),eliminated_factors=total(tab,'hits')+total(tab,'cancelled'),residuals=total(tab,'terms'),
            vanished=total(tab,'cancelled'),batch=total(tab,'batch'),answers=meta['truth'],ties=total(tab,'ties'),
            zeros=sum(int(t['zeros'])==4 for t in tab),opposites=flips,caps=meta['budget_controls'],
            setup=setup,packet_bytes=total(bills,'packet_bytes'),sizes=meta['codec']['sizes'],proof_bytes=(d/'proofs.jsonl.gz').stat().st_size,
            peaks={k:max(int(t['adaptive_'+k]) for t in tab) for k in ('v','width','mul','visits')})
        R.panel.save(dest/(panel+'-times.json'),{m:dict(median_ns=statistics.median(int(t[m]) for t in times),
            sum_ns=total(times,m)) for m in R.modes})
    R.panel.table(dest/'comparison.csv',family)
    R.panel.table(dest/'bounds.csv',details)
    R.panel.save(dest/'totals.json',summary)
    R.panel.save(dest/'counterexample.json',sharp())
    print('OK • 6656 prior, 2304 fresh,',len(details),'symbolic cost comparisons, 1 loss control')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
