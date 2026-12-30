"""Audit the parallel-line pair and the separate cancellation guard."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import generate
from audit import require,verify_claims,reader,order,wire,group,digest,packet,truth
from stress import bound
from collections import Counter

def line_test(sites,coupled):
    ar=[]
    for j in range(3):
        lines={a:{y:r[j+1]for (x,y),r in sites.items()if x-y==a and r[j+1]}for a in (0,2)}
        require(sum(map(len,lines.values()))==sum(row[j+1]!=0 for row in sites.values()),'only two diagonals')
        result=[]
        for p in lines.values():
            require(len(p)>2,'line')
            moments=[sum(v*(y**d)for y,v in p.items())for d in range(31)]
            require(not any(moments[:30])and moments[30],'degree')
            result.append(moments[30])
        cancel=coupled and not j
        require(bool(sum(result))!=cancel,'leading sum')
        if cancel:require(lines[2]=={y-1:-v for y,v in lines[0].items()},'copy')
        ar.append(result)
    return ar

def test(uid,raw,qs):
    coupled=uid=='coupled'
    sites=wire(raw)
    require(len(sites)==733,'support')
    lines=line_test(sites,coupled)
    s=reader.ck.make(raw)
    ev,notes=reader.witness.prepare(s)
    terms=packet(ev.seal,sites)
    require(len(verify_claims(raw,terms))==len(terms),'certificates')
    queries=[]
    for q in qs:
        p=group(sites,*q)
        degrees=[order(p,j,sum(row[j+1]for row in sites.values()))for j in range(4)]
        if abs(q[1])==2:
            require(list(map(abs,degrees))==[31 if coupled else 30,30,30,77],'projection')
        elif q==(1,1):require(degrees[0]==0,'positive diagonal root')
        elif q==(1,-1):require(degrees[:3]==[0,0,0],'negative diagonal root')
        ans=reader.compact_call(ev.seal,*q)
        n,f=truth(p,ans)
        cost=ans['credits']
        require(cost<=ans['reserve']<=24576 and reader.compact_call(ev.seal,*q,cost)==ans,'cap')
        for k in (0,cost-1):
            z=reader.compact_call(ev.seal,*q,k)
            require(not z['words']and not z['stages']and z['denied']and z['decision']=='HOLD','short')
        diff=sum((1<<i)for i in range(4)if n[i]!=ans['words'][i])if f else 0
        m=dict(q=q,orders=degrees,words=ans['words'],nearest=n,uncertain=ans['uncertain'],
               changed=diff,gate=ans['decision'],feasible=f,credits=cost)
        if abs(q[1])==2:m.update(bound(p,3,ans['words']))
        queries.append(m)
    return dict(name=uid,raw=digest(raw),lines=lines,count=len(sites),fee=ev.fee,status=ev.status,
       proofs=terms,notes=notes,queries=queries)
def main(path):
    pair=list(generate.cases(path))
    x,y=(wire(r)for _,r,_ in pair)
    require(y=={(a+3,b+3):row for (a,b),row in x.items()},'translation')
    observations=[test(*v) for v in pair]
    for a,b in zip(*[t['queries']for t in observations],strict=True):
        require(a['nearest']==b['nearest']and a['sign']==b['sign'],'target')
    require([[m['changed']for m in t['queries']]for t in observations]==[[8,0],[0,8]],'translation stress')
    print(json.dumps(dict(translations=observations,guard=test(*generate.guard(path))),sort_keys=True,indent=2))
if __name__=='__main__':main(sys.argv[1])
