"""Score the recovered fields against the physical rows and the original ledger."""
import sys,csv,struct,json,lzma,hashlib
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent
N=H.parent
sys.path[:0]=[str(H),str(N/'paired'),str(N/'price_audit'),str(N/'trim_safety')]
import trim,export,trim_ref
import physical,recount
from sources import truth
from records import fee
from trim import need,port,lens,mirror
def digest(data):return hashlib.sha256(data).hexdigest()
def line(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def fmt(words):return ' '.join('%04x'%k for k in words)
def show(z):return [z['outcome'],fmt(z['words']),z['credits']]
def match(z,t,ref,second,opt,q):
    # Charge exactly the executed guards, whether they passed or failed.
    acc,visits=recount.prep('Port32',opt,q,t[0])
    need(z['visits']==visits==[1]and not z['opens'] and not z['table_bytes']and
        not z['denied']and len(z['trace'])==z['attempts'],'traffic')
    for k,box in enumerate(t):
        if k:acc.update(Add=1,Mult=1)
        tr=z['trace'][k]
        need((tuple(tr['centers']),tr['fraction'],tr['radius'],tr['mask'])==box,'mark geometry')
        centers,f,r,mask=box
        pad=[0 if mask>>i&1 else r for i in range(4)]
        need(ref.contains_y(tuple(x-y for x,y in zip(centers,pad)),tuple(x+y for x,y in zip(centers,pad)),1<<(133+f)),'containment')
        second.normalized(tr)
        words,state,pos,neg=recount.gate(box)
        need(trim_ref.vote(*box)==(tuple(words),state),'corner verdict')
        need(tuple(words)==tuple(tr['words'])and tr['ok']==(state=='YES'),'actual words')
        acc+=pos
        need(tr['cost']==fee(acc),'initial tariff')
        acc+=neg
        if neg:need(tr['negative']==dict(rule='least words or distance',cost=fee(acc),impossible=(state=='IMPOSSIBLE')),'exclusion')
        if state!='HOLD':break
    need(k+1==z['attempts'] and z['outcome']==state and tuple(z['words'])==(tuple(words)if state=='YES'else ()),'delivery')
    need(Counter(z['units'])==acc and z['credits']==fee(acc)<=24576,'numerical tariff')
    possible=ref.feasibility
    need(possible==('POSSIBLE'if second.feasible else'IMPOSSIBLE') and list(ref.closest)==second.closest,'independent reference')
    if state=='YES':need(possible=='POSSIBLE' and ref.check(z['words'])[0]=='PASS' and second.passes(z['words']),'accuracy')
    if state=='IMPOSSIBLE':need(not second.feasible,'exclusion')
def budgets(tree,rom,q,z):
    n=z['credits']
    need(trim.read(tree,rom,q,n)==z,'exact cap')
    for cap in (0,n-1):
        denied=trim.read(tree,rom,q,cap)
        need(denied['denied'] and not denied['words'] and denied['outcome']=='HOLD' and denied['credits']<=cap,'short cap')
def run(src,joint,out):
    out.mkdir(mode=0o700)
    with (joint/'ledger.csv').open()as f:rows=[x for x in csv.DictReader(f)if x['method']=='Port32']
    ix={(x['panel'],x['name'],int(x['q'])):x for x in rows}
    need(len(rows)==len(ix),'identity')
    rom=lens.make()
    paired=mirror.parity_rom(rom);mirror.verify(rom,paired)
    totals=Counter();growth=Counter();changes=[];new=[]
    with lzma.open(out/'packets.xz','xb',preset=2)as packets,lzma.open(out/'events.jsonl.xz','xb',preset=2)as events:
        for panel,name,family,m,raw,qs,reuse in export.read(src):
            grouped={}
            for key,*values in struct.iter_unpack('<5h',raw):
                v=grouped.setdefault(key,[0]*5)
                for j,x in enumerate([1]+values):v[j]+=x
            p=port.build(raw,rom)
            t=trim.build(raw,paired,True)
            need(t==trim.build(raw,rom)and trim_ref.original(t)==p,'full packet')
            boxes=trim_ref.layout(raw,t,rom)
            delta=t[2]>>4
            growth[delta]+=1
            packets.write(t)
            u,v,w=digest(raw),digest(p),digest(t)
            for q in qs:
                prev=ix.pop((panel,name,q))
                z=port.read(p,rom,q)
                need(prev['raw']==u and prev['tree']==v and [prev['result'],prev['words'],int(prev['credits'])]==show(z),'prior vote')
                ref=truth.reference(raw,q)
                extra=physical.Truth(grouped,q)
                alt=trim.read(t,paired,q)
                need(z['trace'][0]==alt['trace'][0],'first gate')
                if z['outcome']!='HOLD' or len(boxes[q])==1:need(alt==z,'retained event')
                match(alt,boxes[q],ref,extra,p,q)
                budgets(t,paired,q,alt)
                r=dict(panel=panel,name=name,family=family,raw=u,q=q,port=v,trim=w,delta=delta,feasible=ref.feasibility,
                       nearest=fmt(ref.closest),before=z['outcome'],after=alt['outcome'],words=fmt(alt['words']),
                       old_cost=z['credits'],credits=alt['credits'],attempts=alt['attempts'],F0=boxes[q][0][1],
                       F_available=boxes[q][-1][1],F_final=alt['trace'][-1]['fraction'])
                new.append(r)
                events.write(line(dict(**r,event=alt)))
                totals.update(queries=1,old_cost=z['credits'],credits=alt['credits'],retry=alt['attempts']-1,
                   extra_available=len(boxes[q])-1,held_before=int(z['outcome']=='HOLD'),old_deliveries=int(z['outcome']=='YES'))
                totals[alt['outcome']]+=1
                if z['outcome']!=alt['outcome']:
                    need(z['outcome']=='HOLD','lost result');changes.append(r)
    need(not ix and len(rows)==totals['queries'],'coverage')
    with (out/'ledger.csv').open('x',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=new[0]);writer.writeheader();writer.writerows(new)
    results=dict(status='PASS',totals=totals,changed=len(changes),growth=growth,rom=digest(paired),peak=max(x['credits']for x in new),
                 confirmed_caps=len(rows),forced_denials=2*len(rows),files={p.name:digest(p.read_bytes()) for p in out.iterdir()})
    (out/'summary.json').write_bytes(line(results))
    print(json.dumps(results,sort_keys=True))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
