"""Pricing and prespecified comparison. One local draw. Never changes any earlier reader."""
import sys,runpy,time,os,copy,json,lzma,struct
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path.insert(0,str(HERE))
import refine as r
import compare as j
from compare import h,s,reader,digest,b,atlas,need,qa
tail=runpy.run_path(str(HOME/'plus_review/audit.py'))
PINS=['plus/PLAN.md','plus/refine.py','plus/experiment.py','quartz/builder.py','quartz/compare.py',
    'plus_review/audit.py','quartz_review/audit.py','precision_challenge/generator.py',
    'plane_truth/oracle.py','lift/lock.json','lift/draw.json','atlas/bench.py','atlas/kernel.py']
def pins():return {f:digest((HOME/f).read_bytes())for f in sorted(PINS)}
def clock():return datetime.now(timezone.utc).isoformat()
def lock():
    h.seed();s.pin_originals()
    d=pins()
    need(d['precision_challenge/generator.py']=='29313029decbc1d469cc93cc7eaecf108a38061d26c69c7cfb19d8f3cf683a41','designer pin')
    s.jwrite(HERE/'lock.json',dict(utc=clock(),files=d))
    print(digest((HERE/'lock.json').read_bytes()))
def bound():
    h.seed();s.pin_originals()
    need(json.loads((HERE/'lock.json').read_bytes())['files']==pins(),'precision freeze')
    return digest((HERE/'lock.json').read_bytes())
def draw():
    tag=bound()
    need(not (HERE/'draw.json').exists(),'draw exists')
    s.jwrite(HERE/'draw.json',dict(lock=tag,utc=clock(),hex=os.urandom(32).hex()))
    print(digest((HERE/'draw.json').read_bytes()))
def seed():
    tag=bound()
    doc=json.loads((HERE/'draw.json').read_bytes())
    key=bytes.fromhex(doc['hex'])
    need(doc['lock']==tag and len(key)==32,'binding')
    return key
def panels(key):
    yield from j.grid()
    gen=s.get('precision_challenge/generator.py','precision_edge')
    for name,fam,rows in gen.generate(key):
        yield 'fresh',name,fam,rows,atlas['ALL']
def addresses(rows,t0,tree,info):
    # Independent grouping using explicit translations on at most three spanning points.
    keys=sorted({u[:2] for u in rows})
    x,y=keys[0]
    span=[(u-x,v-y)for u,v in keys[1:]]
    if span:
        a,b=span[0]
        span=[(a,b)]+[(u,v)for u,v in span[1:]if a*v!=b*u][:1]
    ids=defaultdict(list);lookup={};idx=qa['INDEX']
    for q in atlas['ALL']:
        i=idx[q]
        k=i//18*512+i%18*28
        z=int.from_bytes(t0[k+25:k+27],'little')
        header=t0[k+27]
        if (header&15)!=15 and 183<=z-(header>>4)<=190:
            t=tuple(q[0]*a+q[1]*b for a,b in span)
            ids[t].append(q);lookup[q]=t
    rank=lambda q:(sum(map(abs,q)),*q)
    pairs=sorted((rank(min(group,key=rank)),t)for t,group in ids.items())[:2]
    label={t:i for i,(_,t) in enumerate(pairs,1)}
    reps={i:sc[1:]for i,(sc,_)in enumerate(pairs,1)}
    tags={q:label.get(lookup.get(q),0)for q in idx}
    need(reps==info['representatives'] and info['classes']==len(ids) and info['tagged']==sum(bool(t)for t in tags.values()),'priority')
    buf=bytearray(tree)
    for q,tag in tags.items():
        i=idx[q];k=i//18*512+i%18*28
        need(buf[k+26]>>1==88+tag,'wrong tag')
        buf[k+26]&=1
    for i,q in reps.items():
        k=15472+184*(i-1)
        need(struct.unpack('<4h',buf[k+174:k+182])==(*q,*rows[0][:2])and not any(buf[k+182:k+184]),'stored representative')
        buf[k:k+184]=bytes(184)
    need(bytes(buf)==t0,'unexpected packet change')
    return tags
def pricing(rows,q,tree,buf,e,previous,tag):
    if not tag:
        ex=copy.deepcopy(previous)
        ex['credits']+=2;ex['units']['Compare']+=2
        ex['trace'][0]['cost']+=2
        if ex['negative'] is not None:ex['negative']['cost']+=2
        need(ex==e,'unselected vote')
        return 0
    need(tail['verify_tail'](rows,q,tree,buf,e),'selected vote')
    k=15472+184*(tag-1)
    x,y,u,v=struct.unpack('<4h',tree[k+174:k+182])
    delta=(q[0]-x)*u+(q[1]-y)*v
    step=e['trace'][0]
    words,ok,C=qa['G']['gate'](step['box'])
    C.update(rom=1,Compare=3,Sub=2,Mult=2,Add=1)
    if delta:
        a=delta//2;b=delta-a
        _,_,wt=tail['_tables']()
        F=wt[a+2048]*wt[b+2048]//(1<<344)
        for z in (a,b):
            n=(z+2048 if z<0 else z).bit_count()
            C.update(rom=n+int(z<0),Add=int(z<0),Compare=13,BitAnd=12,LShift=12,Mult=n,RShift=n,wide=2*n)
        C.update(RShift=7,Sub=1,Mult=6,wide=2)
        vals=[int.from_bytes(tree[k:k+46],'little')]
        vals.extend(int.from_bytes(tree[k+i:k+i+32],'little',signed=True)for i in range(46,174,32))
        for z in vals:C['wide']+=int(z.bit_length()+F.bit_length()>511)+int((z*F).bit_length()>511)
    index=qa['INDEX'][q]
    mask=tree[512*(index//18)+28*(index%18)+27]&15
    n=5-mask.bit_count()
    C.update(Add=n,Sub=n,BitAnd=4,LShift=4)
    def cost():return sum(C[k]*v for k,v in qa['PRICE'].items())
    need(step['action']=='refine' and step['cost']==cost() and e['rom_bytes']==2+(C['rom']-1)*44,'gate price')
    reason='refine'
    if not ok:
        negative=qa['_exclude'](step['box'],words,mask,C)
        reason='impossible'if negative else'box'
        need(e['negative']==step['negative'] and e['negative']['cost']==cost(),'negative price')
    need(cost()==e['credits']<=24576 and e['units']=={k:C[k]for k in qa['PRICE']} and e['reason']==reason,'bill')
    return delta
def run(dst):
    key=seed();dst.mkdir()
    buf=r.make();old=b.make()
    wt=qa['verify_rom'](old)
    builds=[];ledger=[];times=[];cuts=set();stat=defaultdict(Counter);names=set()
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as log,lzma.open(dst/'packets.bin.xz','xb',preset=2)as packet:
        for p,name,fam,rows,queries in panels(key):
            need((p,name)not in names,'stream');names.add((p,name))
            raw=reader.pack(rows);rid=digest(raw);qs=tuple(queries)
            before,mm=b.build(rows,old)
            start=time.process_time_ns()
            tree,info=r.build(rows,buf)
            times.append(dict(panel=p,name=name,cpu=time.process_time_ns()-start))
            tags=addresses(rows,before,tree,info)
            packet.write(tree)
            tid=digest(tree);oid=digest(before)
            builds.append(dict(panel=p,name=name,family=fam,raw=rid,tree=tid,original_tree=oid,
                    summary_bytes=len(tree),**{k:v if type(v)is int else s.dump(v)for k,v in info.items()}))
            need(mm['credits']==info['original_estimate'],'base price')
            if p=='fresh':need(len(qs)==544 and set(qs)==set(atlas['ALL']),'coverage')
            for i,q in enumerate(qs,1):
                ov=b.read(before,old,q)
                need(qa['verify'](rows,q,wt,before,ov),'base audit')
                ev=r.read(tree,buf,q)
                d=pricing(rows,q,tree,buf,ev,ov,tags[q])
                ref=s.oracle.reference(rows,q)
                need(ref.feasibility in ('POSSIBLE','IMPOSSIBLE'),'reference unresolved')
                for e in (ov,ev):
                    need(len(e['visits'])<=2 and not e['opens'] and e['attempts']==1 and e['denied']is None,'traffic')
                    need(bool(e['words'])==(e['outcome']=='YES'),'vote')
                    if e['outcome']=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE','false impossibility')
                    if e['outcome']=='YES':need(ref.check(e['words'])[0]=='PASS','false positive')
                prev,now=ov['outcome'],ev['outcome']
                cls=(tags[q],(d>0)-(d<0),len(ev['visits']),now)
                if cls not in cuts:
                    c=ev['credits']
                    need(r.read(tree,buf,q,c)==ev,'exact cap')
                    stop=r.read(tree,buf,q,c-1)
                    need(stop['outcome']=='HOLD' and stop['reason']=='budget' and not stop['words']and stop['denied'] and stop['credits']<c,'cap minus one')
                    cuts.add(cls)
                hdr=dict(panel=p,name=name,family=fam,raw=rid,method='QuartzPlus',tree=tid,original_tree=oid,
                    a=q[0],b=q[1],index=i,tag=tags[q],delta=d)
                data=s.dump(dict(**hdr,event=ev,original=ov)).encode()
                log.write(data+b'\n')
                upper=ref.check(ev['words'])[1]if now=='YES'else''
                ledger.append(dict(**hdr,verdict=now,actual=s.words(ev['words']),credits=ev['credits'],feasible=ref.feasibility,
                    nearest=s.words(ref.closest),reason=ev['reason'],upper=upper,visits=len(ev['visits']),rom=ev['rom_bytes'],
                    before=prev,old_actual=s.words(ov['words']),old_cost=ov['credits'],proof=digest(data)))
                u=stat[p]
                u.update({prev+'->'+now:1,ref.feasibility:1,'calls':1,'selected':int(tags[q]>0),'shifted':int(bool(d)),
                  'changed':int(now==prev=='YES'and ov['words']!=ev['words']),'lost':int(prev=='YES'and now!='YES'),
                  'nonnearest':int(now=='YES'and ev['words']!=ref.closest),'feasible_holds':int(now=='HOLD'and ref.feasibility=='POSSIBLE'),
                  'old_cost':ov['credits'],'cost':ev['credits'],'records':len(ev['visits'])})
                u['max_cost']=max(u['max_cost'],ev['credits'])
            print(p,name,len(qs),info['entries'],info['classes'],info['tagged'],len(ledger),flush=True)
    need(sum(u['calls']for p,u in stat.items()if p!='fresh')==15259 and stat['fresh']['calls']>=544,'panel size')
    for fn,data in [('builds',builds),('ledger',ledger),('host',times)]:s.save(dst/(fn+'.csv'),data)
    info=dict(status='PASS',counts=stat,rows=len(ledger),streams=len(names),cut_tests=sorted(cuts),rom=digest(buf),
          draw=digest((HERE/'draw.json').read_bytes()),freeze=bound())
    s.jwrite(dst/'summary.json',info)
    print(s.dump(info),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    cmd=sys.argv[1]
    if cmd=='freeze':lock()
    elif cmd=='draw':draw()
    elif cmd=='check':print(seed().hex())
    else:run(Path(cmd))
