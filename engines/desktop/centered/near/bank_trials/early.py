"""Optional prefix filter over the exact same proof inputs as the frozen centered reader."""
from pathlib import Path
import sys,json,os,argparse,runpy,hashlib
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from physical import config,read,need,route,bank,schedule,js,sha,Log
from spot import series
E='0cd9c6e6035a2b3e1d7e35f86a6d44779738671f1d78a12fc030845fe3641238'
POLICIES={'Full':(),'Defer':(),'Early40':(40,),'Early56':(56,),'Ladder':(40,56)}
DIRECT={'margin','tiny','nearest','distance'}
LIMIT=1<<2250
def prefix(f,a,k,m,near,horizons):
    phi=sum(map(abs,f))
    stride=[j*a for j in range(1,7)]
    ell=stride[-1].bit_length()
    need(phi<1<<601 and 64<=k<=149 and 0<a<=1<<(k-64),'series range')
    even=[f[6+j]+f[6-j] for j in range(1,7)]
    odd=[(f[6+j]-f[6-j])*stride[j-1] for j in range(1,7)]
    square=[u*u for u in stride]
    x=f[6]+sum(even);checks=0;prev=0
    for stop in horizons+(m,):
        if stop>=m and stop!=m:continue
        for r in range(prev+1,stop+1):
            v=odd if r&1 else even
            if r!=1:
                for j in range(6):v[j]*=square[j]
            x=max(-LIMIT,min(LIMIT,((x*r)<<k)+sum(v)))
        checks+=1
        tau=phi<<((stop+1)*ell-(stop.bit_length()-1))
        y=x<<k
        s=1 if y>tau else -1 if y< -tau else 0
        if stop==m or s>0 or (s<0 and near):
            return (a,k,x,tau,s),stop,checks
        prev=stop
    raise ArithmeticError('missing final comparison')
def salt():
    trial=json.loads((HERE/'draw.json').read_bytes())
    need(trial['lock']==sha((HERE/'lock.json').read_bytes()),'draw')
    sources=json.loads((HERE/'lock.json').read_bytes())
    for name,h in sources['pins'].items():need(sha((HERE/name).read_bytes())==h,'source '+name)
    need(sources['E']==E,'panel')
    v=bytes.fromhex(trial['hex']);need(len(v)==32,'draw size')
    return v
def cases(base,seed):
    p=base/'challenge5/blind.py'
    need(not p.is_symlink() and sha(p.read_bytes())==E,'generator')
    yield from runpy.run_path(str(p))['cases'](seed)
def judge(o):
    rd,stream,ref,img,table=read(o.base,o.intervals)
    slots,_,coverage=schedule(rd,table)
    seed=salt()
    ledger=Log(o.rows);keys=set();counts={};family={};actual=Counter()
    for group,i,t,rows in cases(o.base,seed):
        key=sha(js([t,sorted(rows)]))
        need(i==len(keys) and key not in keys,'serial')
        keys.add(key)
        b=bank(rows,stream,ref)
        q=ref.solve(b,t)
        vote=rd.decide(b,t,img)
        w,status,sig,near,lo,hi,f,bits,rule,pen,proof=vote
        expected='YES' if q['feasible'] else 'NO'
        need((not near or list(w)==q['words']) and status in ('HOLD',expected),'original verdict')
        if status=='YES' and list(w)!=q['words']:need(ref.solve(b,t,w)['delivered_pass'],'original vector')
        member=t==0 or abs(t) in slots
        if member:need(near and expected==status,'coverage')
        route_small=route(t)
        need((proof is not None)==bool(route_small),'route')
        if route_small:
            a,k=route_small
            m=rd.ORDERS[(6*a).bit_length()]
            need(proof==series(f,t),'unclipped audit')
        modes={}
        for policy,horizons in POLICIES.items():
            alt=status
            degree=checks=muls=0;path='wide'
            if route_small:
                if policy!='Full' and rule in DIRECT:path='direct'
                else:
                    state,degree,checks=prefix(f,a,k,m,near,horizons)
                    muls=7*degree+12+checks
                    path='completed' if degree==m else 'early'
                    if degree==m:
                        need(state==proof,'resumed certificate')
                    else:
                        need(state[-1]!=0 and (state[-1]>0 or near),'strict vote')
                        alt='YES' if state[-1]>0 else 'NO'
                        need(alt==expected and (alt=='NO' or ref.solve(b,t,w)['delivered_pass']),'bad early answer')
                    if checks>1:path+='_after_retry'
            need(alt in ('HOLD',expected) and (status=='HOLD' or status==alt),'lost classification')
            modes[policy]=[alt,path,degree,checks,muls]
            for c in (counts.setdefault(policy,Counter()),family.setdefault(group,{}).setdefault(policy,Counter())):
                c[alt]+=1;c['path_'+path]+=1;c['orders']+=degree;c['comparisons']+=checks;c['multiplies']+=muls
                c['gains']+=int(status!=alt);c['losses']+=int(status!='HOLD'and alt!=status)
        actual['covered' if member else 'outside']+=1
        actual['direct_frozen_'+rule]+=1;actual['OPEN']+=int(sig=='OPEN')
        actual['words_equal']+=int(list(w)==q['words'])
        ledger.add([group,i,t,key,member,expected,status,rule,sig,near,sha(js(w)),sha(js(vote)),sha(js(q)),modes])
    need(len(keys)==768 and len(family)==8,'panel')
    return dict(status='PASS',records=ledger.close(),seed=seed.hex(),generator=E,
       fields=['family','index','tick','physical_digest','covered','oracle','frozen','rule','interval','near','word_digest','decision_digest','oracle_digest','policies'],
       policy_fields=['verdict','route','order','comparison_count','multiplication_count'],
       totals=counts,details=family,original=actual,scope='Algorithmic certificate arithmetic only. Other stages are unchanged.')
if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__);config(p)
    print(json.dumps(judge(p.parse_args()),sort_keys=True,indent=2))
