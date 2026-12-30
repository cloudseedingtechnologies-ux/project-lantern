"""Pin the baseline files, supply new input and label callbacks, compare full 32-query totals."""
import sys,csv,io,runpy,json,hashlib,types,collections
from pathlib import Path
R=Path(__file__).resolve().parent
def h(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def freeze():
    b=(R/'draw.json').read_bytes()
    need(h(b)=='c2ba741f2d02d90a80f760fcffe34c0502e8b2ac8f910638b8441aca93521bde','seed pin')
    a=json.loads(b)
    b=(R/'plan.json').read_bytes()
    need(h(b)==a['plan'],'plan pin')
    for f,t in json.loads(b)['source'].items():need(h((R/f).read_bytes())==t,'input '+f)
    return a['seed']
def table(rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    b=io.StringIO()
    w=csv.DictWriter(b,fields,lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return b.getvalue().encode()
def dump(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def run():
    seed=freeze()
    C,E,O,S=[runpy.run_path(str(R/p))for p in ['create.py','../engine.py','../ref/oracle.py','../ref/second.py']]
    tariff=E['tariff']
    seen={t['raw']for t in csv.DictReader((R/'../ref/truth.csv').open())}
    seen.update((R/'../ref/prior.txt').read_text().splitlines())
    base,eager=E['methods']
    calls=[];out=[];errors=[];ref=[]
    for j,f,b,qs in C['draw'](seed):
        name=f+'%03d'%j
        u=h(b)
        sel=eager if j>=64 else base
        r=dict(J=j,family=f,name=name,raw=u,selected=sel)
        out.append(r)
        try:
            need(u not in seen,'repeat')
            seen.add(u)
            gs=S['groups'](b)
            need(len(gs)==j and tuple(sorted(qs))==E['Q'],'J or order')
            t={}
            for q in qs:
                v=O['decide'](b,q)
                r0=v['verdict'];words=tuple(int(x,16)for x in v['words'].split())
                need(r0 in ('YES','IMPOSSIBLE')and S['check'](gs,q,(r0,words))==r0,'ref disagreement')
                t[q]=r0,words
                ref.append(dict(name=name,raw=u,q=q,**v))
            r['YES']=sum(v[0]=='YES'for v in t.values())
            # Only the source and truth callbacks change. All charges and calls are stock.
            scope=dict(tariff.__globals__,inputs=lambda:[('cross',name,u,b,qs)],truth=lambda:{u:t})
            fn=types.FunctionType(tariff.__code__,scope)
            s=[]
            for z in fn():
                calls.append(z)
                s.append(z)
            for m in (base,eager):
                g=[x for x in s if x['method']==m]
                need([x['q']for x in g]==list(qs) and len(set(x['setup']for x in g))==1,'coverage')
                r[m+'_setup']=g[0]['setup']
                r[m+'_query']=sum(x['total']for x in g)
                r[m]=r[m+'_setup']+r[m+'_query']
            r['selector']=r[sel]+515
            r['best']=min(r[base],r[eager])
            r['regret']=r['selector']-r['best']
            r['wrong_arm']=int(r[sel]>r['best'])
            r['delta_B_minus_E']=r[base]-r[eager]
            r['versus_other']=r[eager if sel==base else base]-r['selector']
            r['finished']=1
        except Exception as e:
            r['finished']=0
            errors.append(dict(name=name,error=repr(e)))
    result={}
    for family in ('all',*C['F']):
        rows=[x for x in out if x['finished']and family in ('all',x['family'])]
        if not rows: continue
        worst=max(rows,key=lambda r:r['regret'])
        result[family]=dict(completed=len(rows),totals={k:sum(x[k]for x in rows)for k in (base,eager,'selector','best','regret','wrong_arm','YES')},
             regret_max=worst['regret'],worst=worst['name'],wrong=[x['name']for x in rows if x['wrong_arm']],
             lost_to_other=sum(x['versus_other']<0 for x in rows),
             beats_branch=sum(x['selector']<x[base]for x in rows),beats_eager=sum(x['selector']<x[eager]for x in rows))
    data={'calls.csv':table(calls),'truth.csv':table(ref),'scan.csv':table(out)}
    data['summary.json']=dump(dict(draws=len(out),queries=len(ref),metered=len(calls),failure=errors,results=result,sha256={k:h(v)for k,v in data.items()}))
    return data
if __name__=='__main__':
    data=run()
    if sys.argv[1:]==['--create']:
        for n,b in data.items():
            with (R/n).open('xb')as f:f.write(b)
    for n,b in data.items():need((R/n).read_bytes()==b,n)
    sys.stdout.buffer.write(data['summary.json'])
