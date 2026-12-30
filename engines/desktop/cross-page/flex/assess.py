"""Evaluate the unchanged RayBank and the adaptive-width receiver under identical requests."""
import sys,json,lzma,runpy
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path.insert(0,str(HERE))
import reader_flex as f
from reader_flex import s,g,b,need,c,x,reader
import recheck as rv
audit=s.get('rays_review/audit.py','charged')
def direct(rows,q,buf):
    A=[0]*5
    for a,b,*v in rows:
        t=q[0]*a+q[1]*b
        i,j=divmod(t,64)
        exp=rv.number(buf,(i+32)*44,44)*rv.number(buf,(j+65)*44,44)//c.BIG+29
        A[0]+=exp
        for k,u in enumerate(v,1):A[k]+=u*exp
    return A
def fields(totals,n):
    d,*z=totals
    if n==256:
        data=b''.join(q.to_bytes(47,'little',signed=True)for q in totals)+bytes(21)
        lo=d-2048*29;hi=d+2048*29
        vals=z;radius=262144*29
    else:
        step=361-(n*25//16)
        bits=n*25//16
        e=0
        while any(abs(y)>=1<<(bits+e-1)for y in z):e+=1
        w=[int(u//(1<<e))for u in z]
        cols=[d//(1<<step)]+[j%2**bits for j in w]+[e]
        data=(sum(k*2**(i*bits)for i,k in enumerate(cols))).to_bytes(n,'little')
        A=cols[0]*(1<<step)
        lo=A-2**step-2048*29;hi=A+2**step+2048*29
        vals=[j*2**e for j in w];radius=262144*29+2**e
    cap=128*hi
    return data,[(lo,hi)]+[(max(-cap,u-radius),min(cap,u+radius)) for u in vals]
def charged(original,tree,table,q,event,box,width):
    front=audit.Front('RayBank',original,table,q,24576)
    front.route()
    need(front.redirect==event['redirect']and front.redirect is not None,'address')
    need(event['visits']==[1,16+(width*front.redirect)//512] and not event['virtual'],'slots')
    rec=object.__new__(audit.A.Replay)
    rec.C=Counter(front.count)
    rec.C.update(Compare=1,LShift=5 if width==256 else 8,Add=5 if width==256 else 7,Sub=5,USub=4,min=4,max=4)
    rec.peak=max(abs(y).bit_length()for pair in box for y in pair);rec.mult=0
    word,ok=rec.gate(box)
    need(len(event['trace'])==1 and event['attempts']==1,'gate count')
    stage=event['trace'][0]
    need(stage['action']=='bank' and stage['scale']==c.BIG and list(map(tuple,stage['box']))==box,'interval')
    need(stage['cost']==audit.charge(rec.C)and tuple(stage['words'])==word and stage['ok']==ok,'gate')
    verdict='YES';neg=None;reason='bank'
    if not ok:
        small=rec.tiny(box);reject=small or rec.strict(box,word)
        neg=dict(nonzero=True,tiny=small,impossible=reject,cost=audit.charge(rec.C))
        verdict='IMPOSSIBLE'if reject else'HOLD'
        reason=('tiny'if small else'strict')if reject else'box'
    need(event['outcome']==verdict and event['negative']==neg and event['reason']==reason,'vote')
    need(event['units']==dict(rec.C) and event['credits']==audit.charge(rec.C)and event['rom_bytes']==front.traffic,'work')
    need((event['peak'],event['mult'])==(rec.peak,rec.mult),'widths')
def controls():
    for k in ('lower','upper'):
        raw=(HOME/'bank_boundary'/(k+'.bin')).read_bytes()
        yield k,tuple(reader.unpack(raw)),[(1,0)]
    gen=runpy.run_path(str(HOME/'rays_math/close.py'))
    for delta in ('-1e-28','-1e-30','0','1e-30','9e-29','1e-28','1.25e-28','1.3e-28'):
        rows=gen['rows'](delta)
        yield 'delta_'+delta,rows,[(1,0)]
        if delta in ('1.25e-28','1.3e-28'):
            shifted=tuple((a-122,*z)for a,*z in rows)
            yield 'left_'+delta,shifted,[(1,0)]
    gen,key=g.matrix('grid')
    for n,family,rows,queries in gen.generate(key):
        yield n,rows,queries
def run(dst):
    g.seed();s.pin_originals()
    dst.mkdir()
    table=b.make();check=rv.address(table)
    need(table[:c.END]==c.make()[:c.END],'weights')
    c.certify(c.make())
    logs=[];step=[];stats=Counter()
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as log:
        for name,p,qs in controls():
            raw=reader.pack(p);key=s.digest(raw)
            small,base=b.build(raw,table)
            full,wide=f.build(raw,table)
            need(rv.inactive(small)==rv.inactive(full),'identical grouped base')
            core=rv.inactive(small)
            rv.f0.seals(p,{'Subspace':core},Counter())
            width=wide['width']
            live=[];all_ids=[]
            if core[0]==3:
                flags=int.from_bytes(core[4:24],'little')
                directions=rv.roots(rv.v.group(p),flags)
                keys=sorted(directions,key=lambda j:(-len(check[j]),j))[:7]
                for h in keys:live+=check[h]
                E=len(live)
                expected=0 if not E else 256 if E<=32 else 128 if E<=64 else 64
                need(expected==width and E==wide['records'] and E*width<=8192,'selection')
                label=[len(keys)+8*{0:0,64:0,128:1,256:2}[width]]+keys+[0]*(7-len(keys))
                need(list(full[72:80])==label and list(small[72:80])==[len(keys),*label[1:]],'labels')
                need(not any(full[7680+width*E:]),'tail padding')
            else:need(full==small==core,'plain packet')
            for i,q in enumerate(live):
                # Directional signs and multipliers are bound to the requested address.
                sums=direct(p,q,table)
                for n,T in ((64,small),(width,full)):
                    data,box=fields(sums,n)
                    start=7680+n*i
                    need(T[start:start+n]==data,'record')
                all_ids.append(s.digest(data))
            if len(qs)==544:
                # Every addressed exceptional query, and eight deterministic coverage probes per stream.
                qs=[q for i,q in enumerate(qs)if q in live or i%68==0]
            step.append(dict(name=name,raw=key,tree=s.digest(full),original=s.digest(small),width=width,records=len(live),
                         tail_bytes=width*len(live),checked=len(qs)))
            for q in qs:
                ev=b.read(small,table,q)
                new=f.read(full,table,q)
                need(audit.verify('RayBank',small,table,q,ev),'old charges')
                if q in live:
                    i=live.index(q)
                    sums=direct(p,q,table)
                    data,box=fields(sums,width)
                    charged(small,full,table,q,new,box,width)
                    item=s.digest(small[7680+64*i:7680+64*(i+1)])
                    larger=all_ids[i]
                else:
                    need(ev==new,'unaffected')
                    item=larger=''
                truth=s.oracle.reference(p,q)
                y=x.judge(ev,truth);z=x.judge(new,truth)
                close,decision,_=rv.v.tt(p,q)
                need(truth.closest==close and (decision(close)=='PASS')==(truth.feasibility=='POSSIBLE'),'Taylor')
                for e in (ev,new):
                    if e['words']:need(decision(e['words'])=='PASS','Taylor delivered')
                stats.update({'before_'+y['verdict']:1,'after_'+z['verdict']:1,'checked':1})
                stats['hits']+=int(q in live)
                stats['lost']+=int(y['verdict']=='YES'and z['verdict']!='YES')
                tag=dict(name=name,raw=key,a=q[0],b=q[1],tree=s.digest(full),width=width,redirect=new['redirect'])
                line=s.dump(dict(**tag,event=new,original=ev)).encode()
                log.write(line+b'\n')
                logs.append(dict(**tag,truth=truth.feasibility,nearest=s.words(close),old=y['verdict'],new=z['verdict'],
                     old_actual=y['actual'],actual=z['actual'],old_cost=ev['credits'],new_cost=new['credits'],visited=len(new['visits']),
                     record64=item,record_adaptive=larger,proof=s.digest(line)))
            print(name,width,len(live),len(qs),logs[-1]['old'],logs[-1]['new'],flush=True)
    need(logs[0]['record64']and logs[0]['record64']==logs[1]['record64']and logs[0]['record_adaptive']!=logs[1]['record_adaptive'],'threshold pair')
    need([z['new']for z in logs[:2]]==['YES','IMPOSSIBLE']and all(z['old']=='HOLD'for z in logs[:2]),'truth pair')
    s.save(dst/'ledger.csv',logs);s.save(dst/'builds.csv',step)
    s.jwrite(dst/'summary.json',dict(stats));print(dict(stats))
if __name__=='__main__':run(Path(sys.argv[1]))
