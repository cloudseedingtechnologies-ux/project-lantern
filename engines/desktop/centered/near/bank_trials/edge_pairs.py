"""Optional extra hard controls at the appended proof points and first new omission."""
from pathlib import Path
import sys,os,json
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from extra import group,opts
from physical import bank,need,sha,js,route,order,Log
from spot import evidence
from paired import shape40,shape38,specialize,skeleton,bound
from exact import wire,proof
from early import prefix
def run(o):
    rd,stream,ref,image,_,union,ticks=group(o)
    W=shape40();R=shape38()
    ledger=Log(o.rows);counts={};gaps={}
    for t in [*ticks,union['first_missing']]:
        member=t in ticks
        c=counts.setdefault('added' if member else 'first_omission',Counter())
        a,k=route(t)
        m=order(a)[1]
        main=specialize(W,a,k);shift=specialize(R,a,k)
        gaps[t]={}
        for i in (0,1):
            H=[x+i*y for x,y in zip(main,shift)]
            rows,D,N=skeleton(H)
            meta,d,y=wire(rows)
            need((D,N)==(d,y),'raw interpretation')
            if not i:layout=meta
            else:need(meta==layout,'physical metadata')
            truth,e=proof(t,d,y,55)
            need(truth==('NO' if i else 'YES') and e,'rational proof')
            gaps[t][truth]=e
            for orientation in (1,-1):
                u=t*orientation
                physical=rows if u>0 else [[j,6-s,w,n]for j,s,w,n in rows]
                b=bank(physical,stream,ref)
                q=ref.solve(b,u)
                z=rd.decide(b,u,image)
                sign=evidence(b,u,z,q,ref)
                need(z[1]==truth and z[3] and z[6]==tuple(-198*x for x in H),'reader')
                need(bound(t,b if u>0 else b[::-1],z[6])==(-sign,e),'gap')
                short,j,charges=prefix(z[6],a,k,m,z[3],(40,56))
                need(short[-1]==sign,'short sign')
                c[truth]+=1;c['rule_'+z[8]]+=1;c['early_degree_'+str(j)]+=1;c['interval_'+z[2]]+=1
                ledger.add([u,i,truth,member,e,z[2],z[8],j,charges,sha(js(physical)),sha(js(z)),sha(js(q))])
    return dict(status='PASS',records=ledger.close(),cases=counts,exponents=gaps,
       fields=['T','index','truth','member','exponent','interval','reader_rule','filter_degree','checks','raw','prediction','oracle'],
       overlap='The four signed cases at 4177 also appear in the matched study. The first_omission rows do not imply uniform coverage.')
if __name__=='__main__':
    os.umask(0o077)
    print(json.dumps(run(opts()),sort_keys=True,indent=2))
