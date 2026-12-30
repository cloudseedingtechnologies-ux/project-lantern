"""Stage and whole-policy audit. All addresses are input-ordered and bound to their wire."""
from pathlib import Path
from collections import defaultdict,Counter
from functools import lru_cache
import lzma,sys,json,hashlib
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import ripple as x
import measure as oldcheck
from assay import fmt,dumps,get,listing,tag,sha,need,snapshot,numeric
from measure import taylor,independent
T=1<<taylor.DIGITS

@lru_cache(maxsize=1)
def image():
    r=x.beam.public()
    v=[int.from_bytes(r[k*83:83*k+83]+r[129*83+20*k:129*83+20*k+20],'little')for k in range(129)]
    w=taylor.weights()
    # Direct Taylor checks as an independent interval for every ROM entry.
    for i,y in enumerate(v):
        s=i if i<64 else (i-96)*64
        tick=w[s+2048] if not isinstance(w,dict)else w[s]
        if isinstance(tick,tuple):tick=tick[0]
        need(abs(tick-(y<<(taylor.SCALE-816)))+4 < (2<<(taylor.SCALE-816)),'factor enclosure')
    return v
def fold(rows,a,b,bits=816):
    # Original full precision physical ticks, no compact decoder, split, or per-score lookup.
    v=tuple(k>>(816-bits)for k in image())
    if bits==488:
        bank=x.hy.spectrum.public()[1]
        old=tuple(int.from_bytes(bank[63*i+1:63*i+63],'little')for i in range(129))
        need(old==v[64:]+v[:64],'Q488 bank equivalence')
    block=defaultdict(lambda:[0]*5)
    for x0,y0,n,t,u,r,w in rows:
        k,p=divmod(a*x0+b*y0,64)
        c=block[k];z=v[p]
        c[0]+=n*z;c[1]+=t*z;c[2]+=u*z;c[3]+=r*z;c[4]+=w*z
    return tuple(sum((row[j]*v[k+96])//(1<<bits)for k,row in block.items())for j in range(5)),len(block)
def audit_stage(report,ref,original,q):
    for f,t,centers,hit,y,w,why,risk in report['stages']:
        need(len(t)==5 and t[0]>0 and len(centers)==len(hit)==4,'stage shape')
        need(y=='HOLD'or(y=='YES')==(ref['feasible']=='POSSIBLE'),'stage outcome')
        if y=='YES':
            need(taylor.probed(w,ref['box'],taylor.DIGITS)[1]<=0 or
                 (ref['threshold_identity']and numeric(w)==numeric(ref['nearest'])),'stage delivery')
            need(all((a==b or risk&(1<<j))for j,(a,b)in enumerate(zip(w,ref['nearest'],strict=True))),'risk flags')
        if f==348:
            need(fold(original.distinct,*q,488)==(tuple(t),report['blocks']),'medium fold')
            for j,(lo,hi)in enumerate(ref['box']):
                error=max(abs(b*t[0]-(t[1+j]<<(126+taylor.DIGITS)))for b in (lo,hi))
                need(error<<348<t[0]*T,'medium pre-jam bound')
        if f!=816:
            need(f in (105,348)and all((z-2)*T<=lo<<f<=hi<<f<=(z+2)*T
                for z,(lo,hi)in zip(centers,ref['box'],strict=True)),'old ratio')
            continue
        need(fold(original.distinct,*q)==(tuple(t),report['blocks']),'direct folding')
        d=t[0]
        need((1<<821)<d<(1<<833),'mass')
        G=0
        for j,(n,(lo,hi))in enumerate(zip(t[1:],ref['box'],strict=True)):
            v=n<<126
            need((v-x.beam.E)*T<=lo*d<=hi*d<=(v+x.beam.E)*T,'radial box')
            u=abs(v);m,r=divmod(u,d)
            k=m+int(r*2>d or(r*2==d and m%2))
            G+=((100*(u-k*d)**2-u*u)//(1<<816))
            if not hit[j]:need(ref['zeros']&(1<<j),'structural zero')
        if report['margin']is not None:need(G==report['margin'],'accuracy margin')
def reads(d):
    v=get(d/'receipt.json')
    need(v['files']==listing(d),'manifest')
    return (v,sha((d/'receipt.json').read_bytes()),map(json.loads,(d/'streams.jsonl').read_text().splitlines()))
def trial(src,zsrc,out):
    original,lo,meta=reads(src);prior,hi,zmeta=reads(zsrc)
    strict=original['strict']
    need(prior['parent']==lo,'parent')
    out.mkdir(mode=0o700)
    calls=Counter();beams=Counter();methods=defaultdict(Counter)
    tally=Counter();dest=Counter();peak=Counter()
    with lzma.open(src/'wires.xz')as wires,lzma.open(src/'ledger.jsonl.xz','rt')as ledger, \
         lzma.open(zsrc/'calls.jsonl.xz','rt')as before, \
         (out/'streams.jsonl').open('x')as streams,lzma.open(out/'calls.jsonl.xz','xt',preset=2)as after:
        for m,n in zip(meta,zmeta,strict=True):
            raw=wires.read(20480)
            need(len(raw)==20480 and m['raw']==n['raw']==sha(raw)and m['id']==n['id'],'wire identity')
            H=m['planner']['horizon']
            r=x.make(raw,H);pin=x.receipt(r)
            use=r.route=='Ripple'
            need(use==(n['route']=='Arc12')and (r.setup,r.reads,pin['packet'])==(n['setup'],n['reads'],n['binding']['packet']),'plan')
            if strict:need(x.receipt(x.receive(raw,H,r.state.packet,pin))==pin,'reconstructed')
            if use:s=r.state
            else:
                a=x.ck.make(raw)
                s=x.arc.witness.prepare(a)[0].seal if a else None
            need(bool(s)==bool(n['grouped'])and(not s or s.digest==n['grouped']['packet']),'grouped binding')
            origin=taylor.Original(independent.pack(raw))
            metrics=dict(id=m['id'],raw=m['raw'],binding=pin,route=r.route,reads=r.reads,setup=r.setup)
            streams.write(dumps(metrics)+'\n');streams.flush()
            tested=set()
            for i in range(1,H+1):
                e=json.loads(next(ledger));p=json.loads(next(before));q=e['q']
                need((e['id'],e['index'],q)==(p['id'],p['i'],p['q'])==(m['id'],i,q),'join')
                ref=origin.check(*q,None);k=tuple(ref['nearest'])
                need((e['nearest'],e['truth'],e['zeros'],e['ties'])==
                    (fmt(k),ref['feasible'],ref['zeros'],ref['ties']),'raw reference')
                rec=dict(id=m['id'],i=i,q=q)
                if s:
                    def group(cap):return x.core(s,*q,cap,False)
                    r1=group(x.CAP);j=oldcheck.assess(r1,e,ref,k)
                    audit_stage(r1,ref,origin,q)
                    need(x.core(s,*q,x.CAP,True)==r1,'bulk full trace')
                    if use and (strict or i==1):need(x.ask(r,*q)==r1,'selection')
                    event=r1['plan'],j['y'],r1['direct'],bool(r1['fixes']),bool(r1.get('exact')),r1['attempts']
                    if strict or event not in tested:
                        j['cuts']=oldcheck.probe(r1,group);tested.add(event)
                        tally['group_probe']+=1
                    j.update(direct=r1['direct'],bound=r1['reserve'],prefix=r1['prefix'],fixes=r1['fixes'],
                        extra=r1['extra'],exact=r1.get('exact',()),gate=r1.get('gate',0),bins=r1['bins'],blocks=r1.get('blocks',0),
                        plan=r1['plan'],routes=[r[6]for r in r1['stages']],margin=r1.get('margin'),trace=tag(r1))
                    rec['Ripple']=j
                    for t in (beams,methods[str(r1['plan'])]):
                        t[j['y']]+=1
                        for what in ('cert','miss','sign','v','b','direct'):t[what]+=j[what]
                    tally['all_stages']+=len(r1['stages'])
                    tally['folded']+=bool(r1.get('blocks',0))
                if use:val=j
                else:
                    def dense(t):return x.ask(r,*q,t)
                    d=dense(x.CAP)
                    need(tag(d)==p['Horner']['trace'],'dense reader')
                    val=oldcheck.assess(d,e,ref,k)
                    need(all(p['Horner'][k]==v for k,v in val.items()),'dense result')
                    rec['Horner']=val
                    event='dense',d['route'],d['decision']
                    if strict or event not in tested:
                        val['cuts']=oldcheck.probe(d,dense);tested.add(event)
                        tally['dense_probe']+=1
                    val['trace']=tag(d)
                calls[val['y']]+=1
                for what in ('cert','miss','sign','v','b'):calls[what]+=val[what]
                for what in ('width','mult','v','visits','attempts'):peak[what]=max(peak[what],val[what])
                was=p[n['route']]
                for label,z in [('delivery',lambda a:a['y']=='YES'),('proof',lambda a:a['cert']),
                   ('nearest',lambda a:a['y']=='YES'and not a['mismatch']),('strict',lambda a:a['y']=='IMPOSSIBLE')]:
                    dest[label+'_gain']+=int(bool(z(val))and not z(was))
                    dest[label+'_loss']+=int(bool(z(was))and not z(val))
                dest['changed']+=int(val['y']==was['y']=='YES'and val['w']!=was['w'])
                after.write(dumps(rec)+'\n')
            print(m['id'],r.route,file=sys.stderr,flush=True)
        need(not wires.read()and not ledger.read()and not before.read(),'complete')
    evidence=dict(sources=[lo,hi],files=listing(out),calls=calls,peaks=peak,changes=dest,debug=tally,all_groups=beams,methods=methods,bank=x.beam.build()[1])
    snapshot(out/'receipt.json',evidence)
    print(dumps(evidence))
if __name__=='__main__':trial(*map(Path,sys.argv[1:]))
