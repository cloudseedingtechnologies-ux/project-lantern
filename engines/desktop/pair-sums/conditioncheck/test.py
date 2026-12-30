"""A second conditional coding test. Choices must exist on disk before scoring."""
from pathlib import Path
import os,sys,hashlib,json,math,collections,time
ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'conditioncheck'
sys.path[:0]=[str(p) for p in (HERE,ROOT/'condition',ROOT/'independent')]
from panel import panel
from reuse import need,D,R,E
import reuse as A
def pin():
    path=HERE/'PANEL.sha256'
    need(hashlib.sha256(path.read_bytes()).hexdigest()=='eea38b17c873f6f1a66688ed77bfcee9ae62afccee24533d31ea239f1a60dbcf','panel changed')
    for line in path.read_text().splitlines():
        h,name=line.split('  ')
        need(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,'changed '+name)
def totals(rs):
    entries={}
    for a,b,v,m in rs:
        k=(a,tuple((j,t) for j,t in enumerate(b) if t))
        old=entries.setdefault(k,[0]*65);old[0]+=m
        for j,x in enumerate(v):old[j+1]+=m*x
    return [(k,v[0],tuple(v[1:])) for k,v in sorted(entries.items())]
def generate(dest,first):
    pin()
    if first:dest.mkdir(mode=0o700)
    cached=[None]*36 if first else json.loads((dest/'decisions.json').read_bytes())
    records=[]
    poly=R.coeffs(ROOT/'sources')
    for (seed,groups,width,rs,order,qs),prior in zip(panel(),cached,strict=True):
        st,meta=R.seal(rs,poly);sh,info=R.seal(order,poly)
        need(R.canonical(meta)==R.canonical(info),'state order')
        frame=A.seal(rs,st);old=D.seal(rs,st)
        need(frame==A.seal(order,sh) and old==D.seal(order,sh),'packet order')
        n=A.costs(rs,st)
        need((frame==bytes([0]))==(min(n.values())>64),'cap')
        if frame!=bytes([0]):
            need(sorted(A.decode(st,frame))==totals(rs),'independent weighted values')
            if frame[0]>=5:
                need(A.unpack(st,frame)==[x[2] for x in sorted(rs,key=lambda t:(t[2],t[0],t[1],t[3]))],'rows')
        # A changed packet is rejected by the declaration check even if decodable.
        try:A.verify(rs,st,frame[:-1]+bytes([1^frame[-1]]))
        except ValueError:pass
        else:raise ValueError('changed packet')
        primary,trace=R.ask(st,meta,qs,None if first else prior['trace'])
        second,two=R.ask(sh,info,qs,trace)
        need(R.canonical([primary,trace])==R.canonical([second,two]),'proof order')
        outcomes=[]
        for q,r,rr in zip(qs,primary,second,strict=True):
            method,h=A.answer(st,q,r,frame)
            prior_method,v=D.answer(st,q,r,old)
            need((method,h)==A.answer(sh,q,rr,frame),'delivered order')
            need(v is None or v==h,'previous answer changed')
            outcomes.append(dict(primary=r,method=method,h=h,prior=prior_method,v=v))
        doc=dict(seed=seed,groups=groups,width=width,frame=frame.hex(),old=old.hex(),state=meta['seal'],
                 cost=n,trace=trace,out=outcomes,seal=R.phash(['condition-check-1',meta['seal'],frame.hex()]))
        if not first:need(R.canonical(doc)==R.canonical(prior),'choice changed')
        records.append(doc)
    if first:R.dump(dest/'decisions.json',records)
    need(R.canonical(records)==R.canonical(json.loads((dest/'decisions.json').read_bytes())),'disk decisions')
def score(dest,first):
    import oracle as O
    basis=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    records=json.loads((dest/'decisions.json').read_bytes());rows=[]
    for (seed,g,w,rs,order,qs),item in zip(panel(),records,strict=True):
        need((seed,g,w)==(item['seed'],item['groups'],item['width']),'identity')
        wire=O.densify([t[:3] for t in rs],'initial')
        values=[(*t[:4],a[3]) for t,a in zip(wire,rs,strict=True)]
        for q,row in zip(qs,item['out'],strict=True):
            b,orig=O.problem(values,(*q[0][3:],q[1],q[2]),basis)
            need(orig==row['primary']['old_hex'] and list(q[0])==row['primary']['key'],'key or vector')
            calc=O.summed(b); v=O.judge(calc,orig)
            # Direct full information route with distinct signed Taylor enclosures.
            mass=sum(r[3] for r in rs)
            by_key=totals(rs)
            exact=D.K.box(by_key,q)
            fresh=E.exact_round(exact)
            need(fresh is not None and E.grade(exact,fresh,200)=='PASS','reference interval')
            z=R.payload(fresh)
            check=O.judge(calc,z)
            need(check['status']=='PASS' and (z=='0'*256 or check['upper_ppq']*200<=10**15),'reference')
            if q[0][3]==3:need(v['status']=='PASS' and z==orig=='0'*256,'zero control')
            words=row['h']
            verdict=O.judge(calc,words) if words else None
            if words:
                need(verdict['status']=='PASS' and (words==orig)==(v['status']=='PASS'),'false claim')
                if words!=orig:need(verdict['upper_ppq']*200<=10**15 and z==words,'accuracy or rounding')
            rows.append(dict(key=q[0],groups=g,width=w,mass=mass,old=orig,original=v,direct=z,
                  previous=row['prior'],method=row['method'],words=words,score=verdict,cost=item['cost']))
    overall={}
    for group,control in [('stress',False),('zeros',True)]:
        sub=[t for t in rows if (t['key'][3]==3)==control]
        tally=lambda seq:dict(collections.Counter(seq))
        overall[group]=dict(n=len(sub),old=tally(t['original']['status'] for t in sub),
            prior=tally(t['previous'] for t in sub),latest=tally(t['method'] for t in sub),
            changed_upper_ppq=max((t['score']['upper_ppq'] for t in sub if t['words'] and t['words']!=t['old']),default=None),
            direct=len(sub),unreturned_accurate=sum(t['original']['status']=='PASS' and not t['words'] for t in sub),
            hold=[(t['groups'],t['width'],min(t['cost'].values())) for t in sub if not t['words'] and t['key'][3] in (0,3)])
    overall['ordered_pairs']=len(rows)
    overall['conditional_width']=[min(t['cost']['conditional'] for t in rows),max(t['cost']['conditional'] for t in rows)]
    for k,v in [('summary',overall),('details',rows)]:
        file=dest/(k+'.json')
        if first:R.dump(file,v)
        need(R.canonical(v)==R.canonical(json.loads(file.read_bytes())),'score differs')
    print(json.dumps(overall,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)==1:dest=HERE/'run';first=False
    elif len(sys.argv)==3 and sys.argv[1]=='--propose':dest=Path(sys.argv[2]);first=True
    else:raise SystemExit('test.py [--propose NEW_DIRECTORY]')
    generate(dest,first);score(dest,first)
