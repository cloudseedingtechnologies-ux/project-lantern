"""Retrospective bit-level check, separate from the four locked experiments."""
from pathlib import Path
import os,sys,json,lzma,csv,struct
from collections import Counter
H=Path(__file__).resolve().parent;N=H.parent
sys.path[:0]=[str(H),str(N/'zero_review'),str(N/'relay_cost')]
import signed_gate as device,zero_ref,cost,query
from signed_gate import zero
from grade_side import e,grades,relay,factor,truth,physical,factor_ref,read,digest,dump,fmt,put,packhashes,need,numeric

def validate(box,packet,q,z):
    expect=factor_ref.predict(box,abs(q))
    direct=query.query(packet,q)
    for k,v in direct.items():
        if k in expect:need(json.loads(dump(v))==expect[k],('ordered gate',k))
    base=expect['credits']
    if expect['outcome']=='YES':
        nu=expect['words'].count(0)
        minus=0
        for i,c in enumerate(box[0]):
            if c<0 and expect['words'][i]==0:
                expect['words'][i]=32768
                minus+=1
        expect['units']['Compare']+=4+nu
        expect['units']['Add']+=minus
        expect['signed_cost']=4+nu+minus
        expect['credits']+=4+nu+minus
        need(4+nu+minus<=10,'signed suffix')
    factor_ref.same(z,expect)
    need(z['credits']<=398 and z['visits']==[abs(q)],'bound')
    return base
def stage(raw):
    return cost.measure(raw)
def run(src,previous,dst):
    dst.mkdir(mode=0o700)
    refm=json.loads((previous/'receipt.json').read_bytes())
    need(refm['verified'] and refm['inputs']==packhashes(src)and
        refm['files']=={k:v for k,v in packhashes(previous).items()if k!='receipt.json'},'prior')
    rows=[];summary=[];total=Counter()
    rom=zero_ref.table()
    prev=iter(r for r in e.load(previous/'ledger.csv')if r['method']=='Side102')
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as events,lzma.open(dst/'packets.xz','xb',preset=2)as packets,\
            lzma.open(previous/'packets.xz','rb')as old:
        for p,n,fam,_,raw,qs,_ in read(src):
            h=digest(raw)
            groups=zero_ref.side.duplex.grouped(raw)
            tree,counts=zero.build(raw)
            client=zero.SignedReceiver(raw,tree)
            ph=digest(tree)
            prior=old.read(15872*3)[-15872:]
            need(len(prior)==len(tree)==15872,'physical')
            packets.write(tree)
            view=zero_ref.layout(raw,tree,rom)
            know=zero_ref.signed(raw,tree,rom);nearest=zero_ref.certified(raw,tree,rom)
            routes=zero_ref.routes(raw,tree,rom)
            forecast=zero_ref.side.layout(raw,prior,rom)
            need(counts[5]==sum(a!=b for q in view for a,b in zip(view[q][0][0],forecast[q][0][0])),'change count')
            book=stage(raw)
            need(set(book['marked_queries'])=={q for q in view if view[q][0][1]==498},'marks')
            need(book['keys']==len(groups) and book['mask']==view[1][0][3],'source')
            summary.append(dict(panel=p,name=n,family=fam,raw=h,tree=ph,keys=len(groups),pairs=book['pairs'],
                 marks=book['marks'],mask=book['mask'],base_setup=book['credits'],base_num=book['excluding_range_checks'],
                 base_scratch=book['scratch_upper'],sign_checks=counts[0],by_low=counts[1],walks=counts[2],
                 by_high=counts[3],unknown_checked=counts[4],changes=counts[5]))
            for q in qs:
                key=dict(panel=p,name=n,family=fam,raw=h,method='Zero102',tree=ph,q=q)
                before=next(prev)
                need(all(str(w)==before[k]for k,w in key.items()if k not in ('tree','method'))and
                     before['tree']==digest(prior),'identity')
                a=grades.Access(tree);evt=device.read(a,q)
                line=dump(dict(**key,event=evt))
                z=json.loads(line)['event']
                box,pages=view[q]
                need(a.pages==pages,'access')
                price=z['credits']
                start=validate(box,tree,q,z)
                need(evt==device.read(tree,q,price),'exact cap')
                for cap in (0,price-1):
                    r=device.read(tree,q,cap)
                    need(r['outcome']==r['status']=='HOLD'and r['denied'] and not r['words']and r['credits']<=cap,'short cap')
                if price>start:
                    withheld=device.read(tree,q,start)
                    need(withheld['denied']and withheld['credits']==start and withheld['outcome']=='HOLD' and
                         not withheld['words'],'incomplete final sign proof')
                answer=client.ask(q)
                v=z['outcome'];w=z['words']
                need((v,tuple(w),z['reason'])==(answer.outcome,answer.words,answer.route),'portable')
                ref=truth.reference(raw,q)
                other=physical.Truth(groups,q)
                need(before['nearest']==fmt(ref.closest)==fmt(other.closest)and
                     before['feasible']==ref.feasibility==('POSSIBLE'if other.feasible else'IMPOSSIBLE'),'truth')
                need(v==before['result']==grades.vote(e.reconstruct(box),box,Counter(),ref,other)[0],'result')
                base=[int(t,16)for t in before['words'].split()]
                naive=[32768 if a==0 and b<0 else a for a,b in zip(base,forecast[q][0][0])]
                need(numeric(w)==numeric(base),'numeric change')
                if v=='YES':
                    need(ref.check(w)[0]=='PASS'and other.passes(w),'accuracy')
                    if know[q]and nearest[q]:need(fmt(w)==before['nearest'],'claim')
                if v=='IMPOSSIBLE':need(ref.feasibility==v and not other.feasible,'strict')
                non=int(bool(w)and numeric(w)!=numeric(ref.closest))
                sg=int(bool(w) and not non and fmt(w)!=before['nearest'])
                changed=int(w!=base);replaced=int(w!=naive)
                ok=int(bool(w)and know[q]and nearest[q])
                row=dict(**key,result=v,words=fmt(w),credits=price,attempts=z['attempts'],visits=1,opens=0,
                     table_bytes=0,wide=z['units']['wide'],first=box[1],last=box[1],proof=digest(line),
                     feasible=ref.feasibility,nearest=fmt(ref.closest),nonnearest=non,zero_sign=sg,
                     route=z['reason'],side_words=fmt(base),naive=fmt(naive),side_price=before['credits'],
                     post_price=price-start,changed=changed,naive_different=replaced,word_proof=ok,
                     sign_routes=' '.join(routes[q]))
                other.record(row,z)
                total[v]+=1;total['peak']=max(total['peak'],price)
                total.update(calls=1,credits=price,zero_sign=sg,nonnearest=non,changed=changed,naive_change=replaced,
                    naive_wrong=int(bool(w)and fmt(naive)!=before['nearest']),proved=ok,visits=1,post_price=price-start,
                    denials=2+int(price>start))
                rows.append(row);events.write(line)
        need(next(prev,None)is None and not old.read(1),'inventory')
    put(dst/'ledger.csv',rows);put(dst/'geometry.csv',summary)
    obj=dict(verified=True,events=len(rows),methods=dict(Zero102=total),files=packhashes(dst),inputs=packhashes(src),
             prior=digest((previous/'receipt.json').read_bytes()))
    (dst/'receipt.json').write_bytes(dump(obj))
    print(json.dumps(dict(total=total),sort_keys=True),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    run(*map(Path,sys.argv[1:]))
