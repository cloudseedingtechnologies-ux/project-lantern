"""Isolated 2-D extension. Form a fixed root from rows before seeing any query."""
from pathlib import Path
import sys,os,lzma,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reader import *
import oracle,generator
from datetime import datetime,timezone
from importlib.util import spec_from_file_location,module_from_spec
def load(p,name):
    spec=spec_from_file_location(name,p)
    mod=module_from_spec(spec);spec.loader.exec_module(mod)
    return mod
judge=load(ROOT/'plane_review'/'sieve.py','zeros')
SOURCES=['plane/'+p+'.py'for p in ('bank','reader','project','run')]+['plane/PROTOCOL.md','plane_challenge/generator.py',
         'plane_truth/oracle.py','plane_review/sieve.py','referee/truth.py','freeze.json']
def pins():return {n:digest((ROOT/n).read_bytes())for n in sorted(SOURCES)}
def frozen():
    import freeze
    freeze.check()
    data=json.loads((BASE/'lock.json').read_bytes())
    need(data['files']==pins(),'plane freeze')
def lock():
    jwrite(BASE/'lock.json',dict(files=pins(),utc=datetime.now(timezone.utc).isoformat()))
    print(digest((BASE/'lock.json').read_bytes()))
def draw():
    frozen()
    need(not (BASE/'draw.json').exists(),'no redraw')
    jwrite(BASE/'draw.json',dict(hex=os.urandom(32).hex(),lock=digest((BASE/'lock.json').read_bytes()),utc=datetime.now(timezone.utc).isoformat()))
    print(digest((BASE/'draw.json').read_bytes()))
def seed():
    frozen()
    meta=json.loads((BASE/'draw.json').read_bytes())
    need(meta['lock']==digest((BASE/'lock.json').read_bytes()),'seed lock')
    return bytes.fromhex(meta['hex'])
def form(raw):
    t=clock();bins,ab=table(raw);base=clock()-t
    features={}
    for label in ('Raw','Group','Pair'):
        start=clock()
        if label=='Raw':fields=charges(bins,ab)
        elif label=='Group':fields=after(bins)
        else:fields=local(bins)
        features[label]=(fields,clock()-start)
    start=clock();limits=caps(bins);capcost=clock()-start
    out={};charges_ns={};details={}
    for d in GRIDS:
        start=clock();st=calc(bins,d);body=moments(st,d);ms=clock()-start
        start=clock();bits,inspected=sieve(bins,st,d);ss=clock()-start
        details[d]=(bits,limits,inspected)
        for p in POLICIES:
            tally,tt=features[p if p in features else 'Pair']
            data,tm=(bits,ss) if p=='Sieve'else (limits,capcost)if p=='Rays'else (b'',0)
            start=clock()
            out[d,p]=records(p,d,tally,data,body)
            charges_ns[d,p]=base+tt+ms+tm+clock()-start
    return out,details,charges_ns
def run(dst):
    from sources import pin_originals
    pin_originals()
    s=seed();dst.mkdir()
    tabs={};wall=clock();init={}
    for d in GRIDS:
        start=clock();tabs[d]=make(d);init[d]=clock()-start
    ledger=[];builds=[];host=[];names=set()
    markers={'zero':set(),'negative':set(),'unknown':set()}
    expected=set(generator.ZERO_REQUESTS)
    with lzma.open(dst/'events.jsonl.xz','xb',preset=3)as log:
        for idx,(name,fam,rows0,qs)in enumerate(generator.generate(s)):
            need(name not in names and len(qs)==len(set(qs))==4,'case')
            names.add(name)
            raw=pack(rows0)
            need(tuple(unpack(raw))==tuple(rows0),'round trip')
            rid=digest(raw)
            buf,inf,setup=form(raw)
            reference_zero=judge.zero_flags(rows0)
            ts={k:digest(t) for k,t in buf.items()}
            for d in GRIDS:
                flags,limits,inspected=inf[d]
                got=frozenset(p for j,p in enumerate(RAYS)if flags[j//8]&(1<<(j%8)))
                need(got==reference_zero,'sieve flags')
                got2=frozenset(p for j,p in enumerate(RAYS)if not any(limits[2*j:2*j+2]))
                need(got2==reference_zero,'cap flags')
                builds.append(dict(name=name,family=fam,raw=rid,d=d,keys=len(set(u[:2]for u in rows0)),
                    zeros=len(got),projections=inspected,zero_digest=digest(flags),caps_digest=digest(limits)))
            for (d,p),ns in setup.items():host.append(dict(name=name,d=d,policy=p,query=0,action='setup',ns=ns))
            for j,q in enumerate(qs):
                ref=oracle.reference(rows0,q)
                if bank.ray(*q) in reference_zero:markers['zero'].add((name,q))
                if ref.feasibility=='IMPOSSIBLE':markers['negative'].add((name,q))
                if ref.feasibility=='UNDECIDED':markers['unknown'].add((name,q))
                for d in GRIDS:
                    shift=(idx+j)%5
                    for p in POLICIES[shift:]+POLICIES[:shift]:
                        b=buf[d,p]
                        start=clock()
                        z=read(p,d,tabs[d],*q,b,stats=True)
                        host.append(dict(name=name,d=d,policy=p,query=j+1,action='read',ns=clock()-start))
                        need(z['denied']is None and len(z['trace'])==1 and not z['opens'],'attempts')
                        g=z['trace'][0]
                        lo,hi=zip(*g['box'],strict=True)
                        need(ref.contains(lo[0],hi[0],lo[1:],hi[1:],g['scale']),'bounds')
                        ind.gate_check(g['box'],g['words'],g['ok'])
                        need(bool(z['words'])==g['ok']==(z['status']=='YES'),'gate')
                        verdict,upper=ref.check(g['words'])
                        need(verdict in ('PASS','FAIL') and (not g['ok'] or verdict=='PASS'),'checked')
                        ident=dict(name=name,family=fam,raw=rid,a=q[0],b=q[1],index=j+1,d=d,policy=p,tree=ts[d,p])
                        data=dump(dict(**ident,event=z)).encode()
                        ledger.append(dict(**ident,verdict=z['status'],reason=z['reason'],actual=words(z['words']),proposal=words(g['words']),
                            feasible=ref.feasibility,nearest=words(ref.closest),proposal_verdict=verdict,
                            upper=upper if z['words'] else '',visits=len(z['visits']),rom=z['units']['rom'],rom_bytes=z['rom_bytes'],
                            credits=z['credits'],mult=z['mult'],peak=z['peak'],proof=digest(data)))
                        log.write(data+b'\n')
            if idx%16==15:print(idx+1,len(ledger),flush=True)
    need(len(names)==128 and len(ledger)==7680,'rows')
    need(expected<=markers['zero'] and set(generator.BELOW_FLOOR)<=markers['negative'],'controls')
    save(dst/'ledger.csv',ledger);save(dst/'builds.csv',builds);save(dst/'host.csv',host)
    jwrite(dst/'host.json',dict(init=init,elapsed=clock()-wall))
    jwrite(dst/'summary.json',dict(grid={d:digest(buf)for d,buf in tabs.items()},seed=s.hex(),requests=512,rows=len(ledger),
          tags={k:sorted(v)for k,v in markers.items()}))
    for d,p in product(GRIDS,POLICIES):
        u=[r for r in ledger if r['d']==d and r['policy']==p]
        print(d,p,Counter(r['verdict']for r in u),sum(r['credits']for r in u),max(r['credits']for r in u))
if __name__=='__main__':
    os.umask(0o077)
    cmd=sys.argv[1]
    if cmd=='lock':lock()
    elif cmd=='draw':draw()
    elif cmd=='run':run(Path(sys.argv[2]))
    elif cmd=='check':print(seed().hex())
    else:raise ValueError(cmd)
