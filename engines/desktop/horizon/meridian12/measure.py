"""Whole-policy replay with independent physical truth, per-lane signs and cap tests."""
from pathlib import Path
from collections import Counter,defaultdict
import lzma,hashlib,sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import reader12 as x
from spectrum import old,need,sha
from assay import snapshot,listing,dumps,get,fmt,tag,numeric
sys.path[:0]=[str(D.parent/i)for i in ('delivery10','radial_audit/deliver','orbit_prior/deliver')]
import independent,audit,taylor

def assess(obj,rec,ref,k):
    w=obj['words'];v=obj['credits'];b=obj['visits'];d=obj['decision'];unc=obj['uncertain']
    need(type(v)is int and 0<v<=24576 and not obj['denied'] and obj['width']<=1023 and obj['mult']<=511 and
        0<=b<=15 and obj['attempts']<=10 and v<=obj.get('reserve',24576)<=24576,'charges')
    need((d=='YES'and len(w)==4 and 0<=unc<=15)or
        (d in ('HOLD','IMPOSSIBLE')and not w and not unc),'decision')
    need(d=='HOLD'or(d=='YES')==(ref['feasible']=='POSSIBLE'),'feasibility')
    diff=miss=sign=0
    if w:
        need(taylor.probed(w,ref['box'],taylor.DIGITS)[1]<=0 or
          (ref['threshold_identity']and numeric(w)==numeric(k)),'actual words')
        diff=sum(1<<i for i,(a,b)in enumerate(zip(w,k,strict=True))if a!=b)
        need(diff&~unc==0,('signed mismatch',rec['id'],rec['q'],w,k,unc))
        if diff:
            miss=int(numeric(w)!=numeric(k));sign=1-miss
    return dict(y=d,w=fmt(w),v=v,b=b*512+obj['public_reads'],visits=b,attempts=obj['attempts'],
        width=obj['width'],mult=obj['mult'],miss=miss,sign=sign,mismatch=diff,risk=unc,
        cert=int(d=='YES' and not unc))
def probe(obj,f):
    c=obj['credits']
    need(obj==f(c),'exact paid cap')
    cuts=[]
    for cap in (c-1,0):
        r=f(cap)
        need(r['decision']=='HOLD'and not r['words']and not r.get('stages') and
             not r['uncertain']and 0<=r['credits']<=cap and r['denied'],'undercut')
        cuts.append([cap,r['credits'],r['denied']])
    return cuts
def direction(raw,s):
    ev,notes=x.arc.witness.prepare(s)
    need(ev.fee<=1400000 and ev.width<=1023 and ev.mult<=511 and ev.seal.used<=7680 and
        len(ev.seal.packet)==15872 and list(x.ck.decode(ev.seal.packet))==list(x.ck.decode(s.packet))and
        not any(ev.seal.packet[ev.seal.used:]),'claims')
    checked=audit.verify_claims(raw,ev.proofs)
    points=0;peak=0
    # Invoke the finite-grid decoder against independent projected signs even at unused radii.
    for (j,odd,e,u,v,h,*cuts),r in zip(ev.proofs,checked,strict=True):
        for k,side in r['signs'].items():
            target=audit.nearest((r['total']<<117)+side,4)
            for f in (105,348,532):
                m=x.arc.Meter(600);z=[0]*4;z[j]=r['total']<<(115+f)
                w,rest,fix=x.arc.refine(m.op,ev.seal.packet,k*u,k*v,f,z,[0]*4,1<<j)
                need(not rest and len(fix)==1 and w[j]==target,'decoded sign')
                peak=max(peak,m.credits)
            points+=1
    v=dict(status=ev.status,fee=ev.fee,notes=notes,claims=ev.proofs,used=ev.seal.used,
        mult=ev.mult,width=ev.width,packet=ev.seal.digest,radial_points=points,radial_peak=peak,
        public=ev.public_reads,prepare=s.screen+s.extra+ev.fee,
        reads=20480+((s.used+511)//512)*512+ev.public_reads)
    return ev.seal,v
def main(src,out):
    d=get(src/'receipt.json')
    strict=d['strict']
    need(listing(src)==d['files'],'source')
    out.mkdir(mode=0o700)
    totals=defaultdict(Counter);book=Counter()
    with lzma.open(src/'wires.xz','rb')as wires,lzma.open(src/'ledger.jsonl.xz','rt')as rows, \
        (out/'streams.jsonl').open('x')as meta,lzma.open(out/'calls.jsonl.xz','xt',preset=2)as log:
        for m in map(json.loads,(src/'streams.jsonl').read_text().splitlines()):
            raw=wires.read(20480);need(sha(raw)==m['raw'],'identity')
            ref=taylor.Original(independent.pack(raw))
            p=m['planner'];H=p['horizon']
            r=x.make(raw,H);take=r.route=='Arc12'
            need(take==(p['route']=='Ray'),'branch')
            if strict:need(x.receipt(x.receive(raw,H,r.state.packet,x.receipt(r)))==x.receipt(r),'receiver')
            ws=x.wide.make(raw)
            hs=x.facet_horner.prepare(raw) if take else r.state
            need(hs.raw==sha(raw) and len(hs.packet)==15872 and sha(hs.rom)==x.hy.live.PUBLIC_SHA and
                 hs.details['events'].get('horner_credits',0)<=1400000,'Horner setup')
            need(ws.raw==sha(raw) and len(ws.packet)==15872 and sha(ws.rom)==x.hy.live.PUBLIC_SHA,'dense')
            s=x.ck.make(raw)
            if s:
                pkt,arc=direction(raw,s)
                book.update(n[3]for n in arc['notes'])
                book[arc['status']]+=1
                book['points']+=arc['radial_points'];book['claims']+=len(arc['claims'])
            else:pkt=arc=None
            if take:
                need(pkt==r.state and
                   (r.setup,r.reads)==(p['probe']+arc['prepare'],p['probe_reads']+arc['reads']),'setup')
            else:
                need((r.setup,r.reads)==(p['setup']-m['setup']['Checked']['prepare']+hs.setup,
                    p['reads']-m['setup']['Checked']['reads']+hs.reads),'dense setup')
            info=dict(id=m['id'],raw=m['raw'],route=r.route,setup=r.setup,reads=r.reads,binding=x.receipt(r),
                grouped=arc,horner=dict(prepare=hs.setup,reads=hs.reads,packet=sha(hs.packet),details=hs.details),wide=dict(prepare=ws.setup,reads=ws.reads,packet=sha(ws.packet),details=ws.details))
            meta.write(dumps(info)+'\n');meta.flush()
            probes=set()
            for i in range(1,H+1):
                row=json.loads(next(rows));q=row['q']
                need(row['id']==m['id'] and row['index']==i,'order')
                obj=ref.check(*q,None);nearest=tuple(obj['nearest'])
                need((fmt(nearest),obj['feasible'],obj['zeros'],obj['ties'])==
                    (row['nearest'],row['truth'],row['zeros'],row['ties']),'independent reference')
                rec=dict(id=m['id'],i=i,q=q)
                dense=lambda t:x.facet_read.ask(ws,*q,t)
                horner=lambda t:x.facet_read.ask(hs,*q,t)
                group=lambda t:x.arc.compact_call(pkt,*q,t)
                for k,f in (('Wide',dense),('Horner',horner),('Arc12',group)):
                    if k=='Arc12'and not pkt:continue
                    z=f(24576)
                    summary=assess(z,row,obj,nearest)
                    if k==r.route:
                        if strict or i==1:need(z==x.ask(r,*q),'policy')
                        methods=(k,'Horizon12')
                    else:methods=(k,)
                    key=k,z['decision'],z.get('route'),z.get('plan'),z.get('direct'),bool(z.get('fixes'))
                    if strict or key not in probes:
                        summary.update(cuts=probe(z,f));probes.add(key)
                    for key in methods:
                        c=totals[key];c[summary['y']]+=1
                        for a in ('v','b','cert','sign','miss'):c[a]+=summary[a]
                        for a in ('v','width','mult','visits'):c['peak_'+a]=max(c['peak_'+a],summary[a])
                        c['direct']+=int(z.get('direct',False))
                    if k=='Arc12':
                        summary.update(direct=z['direct'],fixes=z['fixes'],bound=z['reserve'],
                                       prefix=z['prefix'],extra=z['extra'],deferred=z['deferred'])
                        if not z['direct']:
                            need(tag(z['stages'])==tag(row['stage']['stages']),'underlying proof')
                    else:summary.update(route=z['route'])
                    summary['trace']=tag(z)
                    rec[k]=summary
                log.write(dumps(rec)+'\n')
            print('graded',m['id'],r.route,file=sys.stderr,flush=True)
        need(not rows.read()and not wires.read(),'extra row')
    doc=dict(parent=sha((src/'receipt.json').read_bytes()),files=listing(out),proofs=book,counts=totals)
    snapshot(out/'receipt.json',doc)
    print(dumps(doc))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
