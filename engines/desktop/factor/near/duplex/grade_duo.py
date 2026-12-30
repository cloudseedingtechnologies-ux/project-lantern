"""Candidate acquisition plus independent validation. No baseline verdicts are read."""
from pathlib import Path
import sys,json,csv,lzma,struct,os
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent;N=H.parent
sys.path[:0]=[str(H),str(N/'duplex_review'),str(N/'refill')]
from qualify import read,need,dump,put,fmt,digest,packhashes,truth,physical,recount,bounds,vote
import duplex_ref
import reader_duo as impl

class Access:
    def __init__(self,tree):self.pk=tree;self.pages=[]
    def __len__(self):return len(self.pk)
    def __getitem__(self,i):
        need(isinstance(i,slice)and i.step is None and i.start%512==0 and
             0<=i.start<i.stop<=15872 and i.stop-i.start==512,'read length')
        self.pages.append(1+i.start//512)
        return self.pk[i]

def verified(z,box,pages,other,ref):
    need(not z['denied'] and len(z['trace'])==z['attempts']==1 and z['visits']==pages,'address')
    need(z['table_bytes']==0 and not z['opens']and 1<=len(pages)<=2 and max(pages)<=18,'access')
    u=Counter()
    if box[1]==3:u=recount.prep('Port32',b'',1,box)[0]
    x=z['trace'][0];expected='marked'if box[1]==498 else'ordinary'
    need(x['action']==z['reason']==expected or
        x['action']==expected and z['reason']=='uncertain'and z['outcome']=='HOLD','action')
    v,w=vote(x,box,u,ref,other)
    need(z['outcome']==v and z['words']==(w if v=='YES'else[])and z['status']==('YES'if v=='YES'else'HOLD'),'outcome')
    need(z['negative']==x.get('negative')and bool(z['negative'])==(v!='YES'),'negative')
    need(Counter(z['units'])==u and 0<z['credits']==bounds.fee(u)<=324,'recount')
    if v=='YES':need(ref.check(w)[0]=='PASS'and other.feasible and other.passes(w),'valid')
    if v=='IMPOSSIBLE':need(not other.feasible and ref.feasibility=='IMPOSSIBLE','strict')
    return v

def run(src,dst,labels=impl.LABELS,create=None,visit=None,decode=None):
    dst.mkdir(mode=0o700)
    seal=impl.seal if create is None else create
    call=impl.read if visit is None else visit
    check=duplex_ref.layout if decode is None else decode
    table=impl.f.rom()
    need(table==duplex_ref.table(),'rom')
    totals=defaultdict(Counter);rows=[];meta=[]
    with lzma.open(dst/'packets.xz','xb',preset=2)as pk,lzma.open(dst/'events.jsonl.xz','xb',preset=2)as events:
        for p,n,fam,m,raw,qs,_ in read(src):
            h=digest(raw)
            groups={}
            for j,*v in struct.iter_unpack('<5h',raw):
                u=groups.setdefault(j,[0]*5)
                for i,x in enumerate([1,*v]):u[i]+=x
            refs={}
            for q in qs:
                ref=truth.reference(raw,q)
                other=physical.Truth(groups,q)
                need(fmt(ref.closest)==fmt(other.closest)and
                     ref.feasibility==('POSSIBLE'if other.feasible else'IMPOSSIBLE'),'references')
                refs[q]=ref,other
            for t in labels:
                tr=seal(raw,table,t)
                ph=digest(tr)
                pk.write(tr)
                view=check(raw,tr,table,t)
                need(sorted(view)==sorted(impl.TICKS),'addresses')
                marked=[q for q,(b,s)in view.items()if b[1]==498]
                pages=sorted(set(j for _,s in view.values()for j in s))
                need(pages==list(range(1,len(pages)+1)),'layout')
                meta.append(dict(panel=p,name=n,family=fam,raw=h,method=t,tree=ph,keys=len(groups),
                     marks=len(marked),magnitudes=len(set(map(abs,marked))),pages=len(pages),
                     active=4-view[1][0][3].bit_count(),overflow=sum(len(s)>1 for b,s in view.values())))
                for q in qs:
                    ref,other=refs[q]
                    a=Access(tr)
                    result=call(a,table,q,t)
                    price=result['credits']
                    need(call(tr,table,q,t,price)==result,'equality')
                    for cap in (0,price-1):
                        y=call(tr,table,q,t,cap)
                        need(y['outcome']==y['status']=='HOLD'and y['denied']and not y['words']and y['credits']<=cap,'short')
                    e=dict(panel=p,name=n,family=fam,raw=h,method=t,tree=ph,q=q)
                    line=dump(dict(**e,event=result))
                    data=json.loads(line)
                    z=data.pop('event')
                    need(data==e and a.pages==view[q][1],'physical')
                    out=verified(z,*view[q],other,ref)
                    c=totals[t]
                    non=int(bool(z['words'])and list(map(physical.units,z['words']))!=list(map(physical.units,ref.closest)))
                    sign=int(bool(z['words'])and not non and fmt(z['words'])!=fmt(ref.closest))
                    first=z['trace'][0]['fraction']
                    visits=len(a.pages)
                    row=dict(**e,result=out,words=fmt(z['words']),credits=price,attempts=1,visits=visits,
                       opens=0,table_bytes=0,wide=z['units']['wide'],first=first,last=first,proof=digest(line),
                       feasible=ref.feasibility,nearest=fmt(ref.closest),retry=0,nonnearest=non,zero_sign=sign)
                    other.record(row,z)
                    rows.append(row)
                    events.write(line)
                    c.update(calls=1,credits=price,visits=visits,marked=int(first==498),zero_sign=sign,
                       nonnearest=non,denial_checks=2)
                    c[out]+=1;c['peak']=max(c['peak'],price)
    put(dst/'ledger.csv',rows);put(dst/'geometry.csv',meta)
    x=dict(verified=True,events=len(rows),inputs=packhashes(src),files=packhashes(dst),methods=totals)
    (dst/'receipt.json').write_bytes(dump(x))
    print(json.dumps(dict(events=len(rows),methods=totals),sort_keys=True),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    run(*map(Path,sys.argv[1:]))
