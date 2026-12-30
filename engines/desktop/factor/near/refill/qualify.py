"""Read sealed outputs and replay the reference math, packet decoders and charges."""
from pathlib import Path
import csv,json,sys,lzma,os,hashlib,struct
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent
N=H.parent
sys.path[:0]=[str(H),str(N/'refill_review'),str(N/'peak_review'),str(N/'refill_price')]
from compare import read,need,dump,put,fmt,digest,LABELS,f,packhashes
import grade_last as last
from grade_last import truth,physical,recount
import refill_ref,peak_ref
from importlib.util import module_from_spec,spec_from_file_location
bspec=spec_from_file_location('_debit_review',str(N/'refill_price'/'bounds.py'))
bounds=module_from_spec(bspec)
bspec.loader.exec_module(bounds)

def readcsv(path):
    with path.open(newline='')as s:yield from csv.DictReader(s)
def vote(x,box,units,ref,other):
    c,F,r,m=box
    need((tuple(x['centers']),x['fraction'],x['radius'],x['mask'])==box,'decoded')
    last.check_box(box,ref,other)
    other.normalized(x)
    w,v,yes,no=recount.gate(box)
    need(refill_ref.vote(*box)==(tuple(w),v),'vote')
    need(w==x['words']and x['ok']==(v=='YES'),'vector')
    units+=yes
    need(x['cost']==bounds.fee(units),'charge positive')
    if no:
        units+=no
        need(x['negative']['cost']==bounds.fee(units) and x['negative']['impossible']==(v=='IMPOSSIBLE'),'negative')
    return v,w

def check(t,packet,q,bins,eligible,z,ref,other):
    head=packet[:512]
    full=t=='Refill498'
    cold=full or t.endswith('R')
    mark=eligible[0][1]!=3
    n=len(eligible)-int(mark and cold)
    mask=head[2]&15;a=4-mask.bit_count()
    start=refill_ref.guard(eligible)if full else 0
    if not full and mark:units=Counter(Mult=1,Sub=1)
    else:
        units,_=recount.prep('Port32',head,q,eligible[0])
        if full and n>1:
            units.update(LShift=1,RShift=1,Sub=1,Compare=a,BitAnd=a)
            need(z['tie']==(start==0),'guard')
    prev='HOLD';retry=False
    for index,box in enumerate(eligible[start:],start):
        need(prev=='HOLD','dispatch')
        trace=z['trace'][index-start]
        if index==n:
            exact,charge=bounds.cold(bins,q,mask)
            need(box==(exact,498,2,mask)and trace['action']=='refill','cold')
            units+=charge;retry=True
        elif index:units.update(Add=1,Mult=1)
        prev,w=vote(trace,box,units,ref,other)
        if prev!='HOLD':break
    v=prev
    need(1+index-start==len(z['trace'])==z['attempts']<=4 and not z['denied'],'attempt')
    need(z['outcome']==v and z['words']==(w if v=='YES'else[])and z['status']==('YES'if v=='YES'else'HOLD'),'outcome')
    need(Counter(z['units'])==units and z['credits']==bounds.fee(units)<=19581,'recount')
    need(z['visits']==([1,2,3,4,5] if retry else [1])and z['table_bytes']==83*retry and not z['opens'],'visits')
    if v=='YES':
        need(ref.check(w)[0]=='PASS' and other.feasible and other.passes(w),'valid')
    if v=='IMPOSSIBLE':need(not other.feasible and ref.feasibility=='IMPOSSIBLE','strict')
    return retry
def verify(src,guard,folder,out):
    out.mkdir(mode=0o700)
    pin=json.loads((folder/'sealed.json').read_bytes())
    need(packhashes(src)==pin['inputs']and
      {k:v for k,v in packhashes(folder).items()if k!='sealed.json'}==pin['data'],'sealed')
    ix={}
    for r in readcsv(guard/'ledger.csv'):
        key=r['panel'],r['name'],int(r['q']),r['method']
        need(key not in ix,'repeated baseline')
        if r['method']in ('Reserve','Guarded','Extra338'):ix[key]=r
    items=iter(readcsv(folder/'ledger.csv'))
    table=f.rom();refill_ref.verify_rom(table)
    old=refill_ref.parent_rom(table)
    need(len(old)==69649,'layout')
    totals=defaultdict(Counter)
    grades=[];raws=[];bound={}
    with lzma.open(folder/'packets.xz','rb')as packets,lzma.open(folder/'events.jsonl.xz','rb')as events:
        for panel,n,family,m,raw,qs,reuse in read(src):
            h=digest(raw)
            groups={}
            for j,*v in struct.iter_unpack('<5h',raw):
                u=groups.setdefault(j,[0]*5)
                for i,x in enumerate([1,*v]):u[i]+=x
            bins=[groups.get(i)for i in range(-128,129)]
            refs={};pri={}
            for q in qs:
                ref=truth.reference(raw,q)
                other=physical.Truth(groups,q)
                g,r,e=(ix.pop((panel,n,q,s))for s in ('Guarded','Reserve','Extra338'))
                need(g['raw']==r['raw']==e['raw']==h and g['nearest']==r['nearest']==e['nearest']==fmt(ref.closest)==fmt(other.closest),'baseline words')
                need(g['feasible']==r['feasible']==ref.feasibility==('POSSIBLE'if other.feasible else'IMPOSSIBLE'),'feasibility')
                refs[q]=ref,other;pri[q]=g,r
            packets_seen={};scores={}
            for t in LABELS:
                p=packets.read(15872);ph=digest(p)
                packets_seen[t]=p
                if t=='Refill498':
                    view=refill_ref.layout(raw,p,table)
                    parent=digest(refill_ref.original(p))
                    rows,size=refill_ref.groups(p)
                    suffix=p[512:]
                    need(size<=1884 and tuple(tuple(s or (0,)*5)for s in bins)==rows if size else not p[0]&63,'bins')
                else:
                    cold=t.endswith('R')
                    view=peak_ref.layout(raw,p,table,quick=t.startswith('Quick'),cold=cold)
                    if cold:
                        need(p[512:]==suffix and p[:512]==packets_seen[t[:-1]][:512],'cold data')
                    else:need(not any(p[512:]),'compact')
                used=size if t.endswith('R')or t=='Refill498' else 0
                raws.append(dict(panel=panel,name=n,family=family,raw=h,method=t,tree=ph,keys=len(groups),suffix_bytes=used,
                         marks=p[0]&63,max_fraction=max(x[-1][1]for x in view.values())))
                for q in qs:
                    key=panel,n,h,q,t,ph
                    line=events.readline();x=json.loads(line)
                    z=x.pop('event');l=next(items)
                    need(key==(x['panel'],x['name'],x['raw'],x['q'],x['method'],x['tree'])and x['family']==family,'match')
                    need(all(str(v)==l[k]for k,v in x.items())and l['proof']==digest(line),'entry')
                    r,other=refs[q]
                    retried=check(t,p,q,bins,view[q],z,r,other)
                    outc=z['outcome'];words=fmt(z['words'])
                    prev,alt=pri[q]
                    direct=dict(result=outc,words=words,credits=z['credits'],attempts=z['attempts'],visits=len(z['visits']),
                                opens=0,table_bytes=z['table_bytes'],wide=z['units']['wide'],first=z['trace'][0]['fraction'],
                                last=z['trace'][-1]['fraction'])
                    need(all(l[k]==str(v) for k,v in direct.items()),'ledger')
                    if t=='Refill498':
                        need(parent==prev['tree'],'prior')
                        if prev['result']!='HOLD':
                            need((outc,words,l['credits'])==(prev['result'],prev['words'],prev['credits']),'guarded lost')
                        if alt['result']!='HOLD':need(outc==alt['result'],'old status')
                    elif t.endswith('R'):
                        before=scores[q,t[:-1]]
                        if before[0]!='HOLD':need(before==(outc,words,l['credits']),'first stage')
                    scores[q,t]=outc,words,l['credits']
                    non=int(bool(words) and list(map(physical.units,z['words']))!=list(map(physical.units,r.closest)))
                    sz=int(bool(words)and not non and words!=fmt(r.closest))
                    row=dict(**l,feasible=r.feasibility,nearest=fmt(r.closest),retry=int(retried),nonnearest=non,zero_sign=sz,
                             baseline=alt['result'],baseline_words=alt['words'],baseline_cost=alt['credits'])
                    grades.append(row)
                    u=totals[t]
                    u.update(calls=1,credits=z['credits'],nonnearest=non,zero_sign=sz,visits=len(z['visits']),retry=int(retried),
                      lost=int(alt['result']=='YES'and outc!='YES'),gain=int(alt['result']!='YES'and outc=='YES'),
                      new_exclusion=int(alt['result']!='IMPOSSIBLE'and outc=='IMPOSSIBLE'),lost_exclusion=int(alt['result']=='IMPOSSIBLE'and outc!='IMPOSSIBLE'),
                      changed=int(alt['result']==outc=='YES'and words!=alt['words']))
                    u['peak']=max(u['peak'],z['credits'])
                    u[outc]+=1
        need(not packets.read(1) and not events.read(1) and next(items,None)is None and not ix,'end')
    need(len(grades)==pin['rows'] and len(raws)==pin['streams']*5,'coverage')
    put(out/'grades.csv',grades);put(out/'geometry.csv',raws)
    info=dict(verified=True,files=packhashes(out),methods=totals,events=len(grades),prior=digest((guard/'ledger.csv').read_bytes()))
    (out/'receipt.json').write_bytes(dump(info))
    print(json.dumps(dict(events=len(grades),methods=totals),sort_keys=True),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    verify(*map(Path,sys.argv[1:]))
