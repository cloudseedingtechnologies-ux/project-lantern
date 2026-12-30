"""Port32 stress probes. Raw q=1 proof is independent in evidence.py.
Also cross-check every one of 32 queries using the earlier desktop raw reader,
independent packet parsers and separate vote checker.
"""
from pathlib import Path
import sys,hashlib,os,json,struct
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'paired')]
from evidence import need,oracle
from row import pair
from form import streams
from lens_edge import FACTORS
import roster as z
def co(raw):
    d=[0]*256;v=[[0]*256 for _ in range(4)]
    for k,*a in struct.iter_unpack('<5h',raw):
        need(-128<=k<128,'fixture key')
        d[k+128]+=1
        for j,x in enumerate(a):v[j][k+128]+=x
    return d,v
def shape(s,t):
    d,v=co(s);e,u=co(t)
    need(v==u and len(v)==4 and all(any(r)for r in v),'numerators')
    p=[1]
    for f in FACTORS[:32]:
        p=[a-b for a,b in zip([0]*f+p,p+[0]*f)]
    diff=[a-b for a,b in zip(e,d)]
    need(diff==[0]*35+p+[0]*(221-len(p)),'count proof')
    need(sum(diff)==0 and sum(map(abs,diff))==2192,'moved rows')
    return dict(factors=FACTORS[:32],shift=35,moved=1096,total=2048,
                min_count=min(d+e),max_count=max(d+e),
                max_column=[max(map(abs,c))for c in v])
def inputs():
    both=pair();control=tuple(streams())
    for name,raw in zip(('mass_yes','mass_no','side_yes','side_no'),(*both,*control),strict=True):
        yield name,raw
def file(path,b,init):
    if init:
        with path.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(not path.is_symlink()and path.read_bytes()==b,'bytes '+path.name)
def verify(init=False):
    p=HERE/'records'
    if init:p.mkdir(mode=0o700)
    need(p.is_dir()and not p.is_symlink(),'preserved records')
    cases=dict(inputs())
    count=shape(cases['mass_yes'],cases['mass_no'])
    roms={t:z.rom(t) for t in z.NEW}
    result={};packets={};audit=Counter()
    logs=[]
    for name,raw in cases.items():
        file(p/(name+'.raw'),raw,init)
        independent=oracle(raw)
        status='YES'if name.endswith('yes')else 'IMPOSSIBLE'
        need(independent['outcome']==status,'direct sign')
        truth={q:z.truth.reference(raw,q) for q in z.finite.TICKS}
        refs=truth[1]
        need((refs.feasibility=='POSSIBLE')==(status=='YES') and refs.closest==(1,0,0,0),'two referees')
        data={};packets[name]={}
        for t,r in roms.items():
            buf=z.build(t,raw,r)
            boxes=z.validate(t,raw,buf,r)
            packets[name][t]=buf
            outcomes=Counter()
            credits=pages=cost=peak=changed=0
            if t=='Port32':
                file(p/(name+'.port'),buf,init)
                need(len(buf)==15872 and buf[:7]==bytes.fromhex('021d0000800100'),'allocation')
                need([q for q in z.finite.TICKS if boxes(q)[1]==226]==[-1,1],'precision')
            for q,ref in truth.items():
                ev=z.read(t,buf,r,q)
                z.core.check(ev,ref,boxes(q))
                bill=ev['credits']
                need(sum(z.meter.PRICE[k]*x for k,x in ev['units'].items())==bill<=24576,'charged')
                need(z.read(t,buf,r,q,bill)==ev,'exact budget')
                for short in (0,bill-1):
                    w=z.read(t,buf,r,q,short)
                    need(w['denied'] and not w['words'] and w['outcome']=='HOLD','stop')
                audit['record']+=1;audit['budget_controls']+=3
                outcomes[ev['outcome']]+=1;credits+=bill;peak=max(peak,bill)
                pages+=len(ev['visits'])
                changed+=bool(ev['words']and ref.closest!=tuple(ev['words']))
                entry=dict(name=name,q=q,method=t,raw=z.sha(raw),packet=z.sha(buf),expected=ref.feasibility,
                           closest=ref.closest,words=ev['words'],proposal=ev['trace'][0]['words'],
                           outcome=ev['outcome'],reason=ev['reason'],cost=bill,visits=ev['visits'],
                           raw_pages=ev['opens'],attempts=ev['attempts'])
                logs.append(entry)
                if q==1:
                    focus=ev
                    if t=='Port32':
                        need(ev['outcome']=='HOLD' and bill==203 and ev['reason']=='uncertain','Port HOLD')
            for position in (0,3,21,499,15871):
                bad=bytes(z.test.mutate(buf,position))
                try:z.validate(t,raw,bad,r)
                except (ValueError,ArithmeticError):audit['mutations_rejected']+=1
                else:raise ArithmeticError('changed packet accepted')
            data[t]=dict(packet=z.sha(buf),votes=outcomes,credits=credits,peak=peak,
                         pages=pages,changed=changed,focus=focus if t=='Port32' else
                         [focus['outcome'],focus['credits'],focus['trace'][0]['fraction']])
        result[name]=dict(raw=z.sha(raw),raw_oracle=independent,readers=data)
    for label in ('mass','side'):
        a=packets[label+'_yes'];b=packets[label+'_no']
        same={t:a[t]==b[t]for t in z.NEW}
        need(same['Port32']==(label=='mass'),'packet comparison')
        count[label+'_identical']=same
    need(len(logs)==4*32*9,'panel')
    file(p/'ledger.jsonl',b''.join((json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()for x in logs),init)
    return dict(status='PASS',count_proof=count,controls=audit,records=result,
                ledger_sha256=z.sha((p/'ledger.jsonl').read_bytes()),roms={t:z.sha(r)for t,r in roms.items()})
if __name__=='__main__':
    os.umask(0o077)
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__,'use -IBS')
    need(sys.argv[1:]in ([],['--init']),'options')
    print(json.dumps(verify(bool(sys.argv[1:])),sort_keys=True,indent=2))
