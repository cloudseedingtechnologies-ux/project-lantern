"""Independent contacts, actual Factor meter, old-reference joins and two physical tests."""
from pathlib import Path
import sys,csv,struct,lzma,os,json
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent;N=H.parent
sys.path[:0]=[str(H),str(N/'factor'),str(N/'side_review')]
import evaluate as e
from evaluate import Access,relay,grades,factor,truth,physical,factor_ref,read,digest,dump,fmt,put,packhashes,need
import side,side_ref
LABELS=('Factor498','Low102','Side102')

def lowview(raw,orig,packet):
    """Ordinary control, built by the independent grid enumeration and exact sign."""
    m,base=side_ref.duplex.survey(raw)
    data=bytearray(orig)
    view={}
    for q,((xs,F,r,mask),values) in base.items():
        c=list(xs)
        if F==102:
            d,nums=values
            for i,z in enumerate(xs):
                t=side_ref.contact(z,F)
                if t is None:continue
                h=nums[i]
                s=(abs(h)<<127)-t*d
                c[i]=(-1 if h<0 else 1)*((t<<101)+(s>0)-(s<0))
                start=(abs(q)-1)*512+256*(q>0)+2+63*i
                data[start:start+63]=c[i].to_bytes(63,'little',signed=True)
        view[q]=((tuple(c),F,r,mask),[abs(q)])
    need(data==packet,'low packet')
    return view

def numeric(w):
    return tuple(map(physical.units,w))

def run(src,dst,earlier=None):
    dst.mkdir(mode=0o700)
    table=side_ref.table()
    stats=defaultdict(Counter)
    rows=[];meta=[];contacts=[]
    prev=iter(e.load(earlier/'ledger.csv')) if earlier else None
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2) as events,lzma.open(dst/'packets.xz','xb',preset=2) as packets:
        for p,n,fam,m,raw,qs,_ in read(src):
            h=digest(raw)
            g={}
            for k,*vs in struct.iter_unpack('<5h',raw):
                u=g.setdefault(k,[0]*5)
                for j,x in enumerate([1,*vs]):u[j]+=x
            base=relay.Receiver(raw);orig=base.packet
            lo,lo_count=side.build(raw,'low')
            full,summary=side.build(raw)
            receiver=side.SideReceiver(raw,full)
            direct=side_ref.duplex.layout(raw,orig,table,'Duplex498')
            simple=lowview(raw,orig,lo)
            final=side_ref.layout(raw,full,table)
            paths=side_ref.routes(raw,full,table)
            cert=side_ref.certified(raw,full,table)
            counts=Counter(k for cells in paths.values()for k in cells)
            flagged=sum(x[0][1]==102 and 'unknown'in paths[q] for q,x in final.items())
            contact_ct=sum(counts[x] for x in ['q250','tie','q656'])+summary[5]
            need(contact_ct==summary[0]==lo_count[0] and tuple(counts[x]for x in ('q250','tie','q656'))==
                  (summary[1],summary[2],summary[4]),'contact counts')
            need(sum(final[q][0][1]==102 and bool({'q656','unknown'}&set(z))for q,z in paths.items())==summary[3],'walks')
            need(sum(a!=b for q in direct for a,b in zip(direct[q][0][0],final[q][0][0]))==summary[6],'changes')
            meta.append(dict(panel=p,name=n,family=fam,raw=h,keys=len(g),mask=direct[1][0][3],marks=counts['marked'],
                 contacts=summary[0],by_low=summary[1],ties=summary[2],walks=summary[3],by_high=summary[4],
                 unproved_contacts=summary[5],uncertain_ordinary=flagged,changed=summary[6],low_changes=lo_count[6],
                 proved_queries=sum(cert.values())))
            for q,ch in paths.items():
                for i,route in enumerate(ch):
                    old=direct[q][0][0][i];new=final[q][0][0][i]
                    if route not in ('zero','away','marked'):
                        contacts.append(dict(panel=p,name=n,raw=h,q=q,lane=i,route=route,before=old,
                         low=simple[q][0][0][i],after=new,difference=new-old))
                    need(abs(old-new)<=2 and (old==new or final[q][0][1]==102),'displacement')
            actual={q:(truth.reference(raw,q),physical.Truth(g,q))for q in qs}
            result={}
            for tag,tree,views in zip(LABELS,(orig,lo,full),(direct,simple,final),strict=True):
                ph=digest(tree);packets.write(tree)
                for q in qs:
                    ref,other=actual[q]
                    need(fmt(ref.closest)==fmt(other.closest)and
                         ref.feasibility==('POSSIBLE'if other.feasible else'IMPOSSIBLE'),'references')
                    key=dict(panel=p,name=n,family=fam,raw=h,method=tag,tree=ph,q=q)
                    box,pages=views[q]
                    tracked=Access(tree)
                    event=factor.read(tracked,b'',q)
                    line=dump(dict(**key,event=event))
                    z=json.loads(line)['event']
                    need(tracked.pages==pages and factor_ref.audit(box,z,abs(q)),'audit')
                    cost=z['credits']
                    need(factor.read(tree,b'',q,cost)==event,'edge')
                    for cap in (cost-1,0):
                        denial=factor.read(tree,b'',q,cap)
                        need(denial['denied'] and denial['credits']<=cap and not denial['words']and
                             denial['outcome']==denial['status']=='HOLD','denial')
                    v=z['outcome'];words=z['words']
                    gate=e.reconstruct(box)
                    need(v==grades.vote(gate,box,Counter(),ref,other)[0],'corner')
                    if tag!='Low102':
                        check=(receiver if tag=='Side102' else base).ask(q)
                        need((check.outcome,check.words,check.route)==(v,tuple(words),z['reason']),'portable')
                    if tag=='Factor498':
                        result[q]=(v,words,cost)
                        if prev:
                            r=next(prev)
                            need(all(str(u)==r[k]for k,u in key.items())and (v,fmt(words),cost,digest(line))==
                                 (r['result'],r['words'],int(r['credits']),r['proof']),'prior experiment')
                    else:need(v==result[q][0],'lost')
                    if v=='YES':need(ref.check(words)[0]=='PASS'and other.passes(words),'valid')
                    if v=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE'and not other.feasible,'strict')
                    non=int(bool(words)and numeric(words)!=numeric(other.closest))
                    sg=int(bool(words)and not non and words!=other.closest)
                    if tag=='Side102' and cert[q]:
                        need(numeric(gate['words'])==numeric(other.closest) and non==0,'nearest')
                    prevnon=int(bool(words) and numeric(result[q][1])!=numeric(other.closest))
                    changed=int(numeric(result[q][1])!=numeric(words))
                    c=stats[tag]
                    c[v]+=1;c['peak']=max(c['peak'],cost)
                    c.update(calls=1,credits=cost,attempts=z['attempts'],visits=1,retry=int(z['attempts']>1),
                             denial_checks=2,nonnearest=non,zero_sign=sg,changed=changed,
                             restored=int(prevnon and not non),regressed=int(non and not prevnon),
                             proved_nearest=int(tag=='Side102' and cert[q] and v=='YES'),
                             unknown=int(tag=='Side102' and not cert[q]))
                    row=dict(**key,result=v,words=fmt(words),credits=cost,attempts=z['attempts'],visits=1,
                             opens=0,table_bytes=0,wide=z['units']['wide'],first=box[1],last=box[1],proof=digest(line),
                             feasible=ref.feasibility,nearest=fmt(other.closest),retry=int(z['attempts']>1),
                             nonnearest=non,zero_sign=sg,route=z['reason'],changed=changed,
                             certified=int(cert[q])if tag=='Side102'else'',source_order=qs.index(q)+1)
                    other.record(row,z)
                    rows.append(row);events.write(line)
        need(not prev or next(prev,None)is None,'end')
    put(dst/'ledger.csv',rows);put(dst/'geometry.csv',meta)
    if contacts:put(dst/'contacts.csv',contacts)
    report=dict(verified=True,methods=stats,events=len(rows),inputs=packhashes(src),files=packhashes(dst),
        prior=digest((earlier/'receipt.json').read_bytes()) if earlier else None)
    (dst/'receipt.json').write_bytes(dump(report))
    print(json.dumps(dict(events=len(rows),side=stats['Side102'],low=stats['Low102']),sort_keys=True),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    run(*map(Path,sys.argv[1:]))
