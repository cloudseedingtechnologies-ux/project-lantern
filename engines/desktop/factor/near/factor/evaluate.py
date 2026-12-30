"""Verify table-free reconstruction and factorized proof against actual Duplex evidence."""
from pathlib import Path
import sys,os,struct,csv,lzma,json
from collections import Counter
H=Path(__file__).resolve().parent;N=H.parent;D=N.parent
sys.path[:0]=[str(p)for p in (H,D/'halo',N/'slim_constants',N/'duplex',N/'factor_review')]
import relay,grade_duo as grades,factor,factor_ref
from grade_duo import Access,read,need,dump,put,fmt,digest,packhashes,truth,physical,recount,duplex_ref
def load(p):
    with p.open(newline='')as f:yield from csv.DictReader(f)

def run(src,prior,dst):
    dst.mkdir(mode=0o700)
    receipt=json.loads((prior/'receipt.json').read_bytes())
    need(receipt['verified'] and receipt['inputs']==packhashes(src)and
        receipt['files']=={k:v for k,v in packhashes(prior).items()if k!='receipt.json'},'parent')
    old=(r for r in load(prior/'ledger.csv')if r['method']=='Duplex498')
    rows=[];meta=[];c=Counter()
    with lzma.open(prior/'packets.xz','rb')as packets,lzma.open(dst/'events.jsonl.xz','xb',preset=2)as events:
        for p,n,fam,m,raw,qs,_ in read(src):
            h=digest(raw)
            grp={}
            for k,*v in struct.iter_unpack('<5h',raw):
                u=grp.setdefault(k,[0]*5)
                for i,x in enumerate([1,*v]):u[i]+=x
            tree=packets.read(15872)
            need(len(packets.read(15872))==15872,'pair')
            ph=digest(tree)
            public=relay.Receiver(raw,tree)
            need(public.packet==tree,'all packet bytes')
            view=duplex_ref.layout(raw,tree,duplex_ref.table(),'Duplex498')
            marks=sum(x[0][1]==498 for x in view.values())
            occ=len({abs(x)for x in grp if x})
            meta.append(dict(panel=p,name=n,family=fam,raw=h,tree=ph,keys=len(grp),pairs=occ,
                             active=4-view[1][0][3].bit_count(),marks=marks))
            for q in qs:
                answer=public.ask(q)
                access=Access(tree)
                event=factor.read(access,b'',q)
                box,addresses=view[q]
                need(access.pages==addresses==[abs(q)],'page')
                entry=dict(panel=p,name=n,family=fam,raw=h,method='Factor498',tree=ph,q=q)
                line=dump(dict(**entry,event=event));z=json.loads(line)['event']
                need(factor_ref.audit(box,z,abs(q)),'independent proof')
                cost=z['credits']
                need(event==factor.read(tree,b'',q,cost),'exact')
                for cap in (cost-1,0):
                    bad=factor.read(tree,b'',q,cap)
                    need(bad['denied']and bad['credits']<=cap and bad['outcome']==bad['status']=='HOLD'and not bad['words'],'short')
                r=next(old)
                need(all(r[k]==str(x)for k,x in entry.items()if k!='method'),'pair')
                v=z['outcome'];words=fmt(z['words'])
                need((v,words)==(r['result'],r['words'])and (v,words,z['reason'])==
                    (answer.outcome,fmt(answer.words),answer.route),'packet and words')
                ref=truth.reference(raw,q);other=physical.Truth(grp,q)
                need(r['nearest']==fmt(ref.closest)==fmt(other.closest) and
                    r['feasible']==ref.feasibility==('POSSIBLE'if other.feasible else'IMPOSSIBLE'),'physical')
                grades.vote(dict(**reconstruct(box)),box,Counter(),ref,other)
                other.record(r,z)
                if v=='YES':need(ref.check(z['words'])[0]=='PASS','accuracy')
                if v=='IMPOSSIBLE':need(ref.feasibility==v,'exclusion')
                retry=z['attempts']>1
                row=dict(**entry,result=v,words=words,credits=cost,attempts=z['attempts'],visits=1,
                       opens=0,table_bytes=0,wide=z['units']['wide'],first=box[1],last=box[1],proof=digest(line),
                       feasible=r['feasible'],nearest=r['nearest'],retry=int(retry),nonnearest=r['nonnearest'],
                       zero_sign=r['zero_sign'],route=z['reason'],duplex_credits=r['credits'])
                events.write(line);rows.append(row)
                c.update(calls=1,credits=cost,visits=1,retry=int(retry),nonnearest=int(r['nonnearest']),
                     zero_sign=int(r['zero_sign']),marked=int(box[1]==498),denial_checks=2,
                     cost_up=int(cost>int(r['credits'])),duplex_credits=int(r['credits']))
                c[v]+=1;c['peak']=max(c['peak'],cost)
        need(not packets.read(1)and next(old,None)is None,'end')
    put(dst/'ledger.csv',rows);put(dst/'geometry.csv',meta)
    x=dict(verified=True,events=len(rows),inputs=packhashes(src),files=packhashes(dst),
           methods=dict(Factor498=c),prior=digest((prior/'receipt.json').read_bytes()))
    (dst/'receipt.json').write_bytes(dump(x))
    print(json.dumps(dict(events=len(rows),methods=x['methods']),sort_keys=True),flush=True)

def reconstruct(box):
    X,F,r,m=box
    w,v,yes,no=recount.gate(box)
    t=dict(centers=X,fraction=F,radius=r,mask=m,words=w,ok=v=='YES',cost=grades.bounds.fee(yes))
    if no:t['negative']=dict(impossible=v=='IMPOSSIBLE',cost=grades.bounds.fee(yes+no))
    return t
if __name__=='__main__':
    os.umask(0o077)
    run(*map(Path,sys.argv[1:]))
