from pathlib import Path
from collections import Counter
import csv,sys,json,hashlib,struct,runpy,io,types
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P),str(P/'src/duet8'),str(P/'src/eager6')]
import duet as d,fees,eager,eager_meter,charge_gate as gate,branch
import generate,oracle,second,lanecode as L,aux
from cache32 import need,Q,H
from fractions import Fraction
T=('flat','uniform','dyad','any')
M=('EagerReuse','DuetLocal')
def table(rows):
    f=io.StringIO()
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    return f.getvalue().encode()
def setups(raw,m):
    # Observe the single group sweep. Append the original EE3.3 diagnostic lane.
    seen=[]
    class Tap:
        def _group(self,raw):
            g=branch.relay._group(raw);seen.append(g);return g
        def __getattr__(self,n):return getattr(branch.relay,n)
    class Overlay:
        relay=Tap()
        def __getattr__(self,n):return getattr(branch,n)
    f=eager.seal if m==M[0] else d._start
    start=types.FunctionType(f.__code__,dict(f.__globals__,relay=Tap(),branch=Overlay()))
    pk=start(raw)if m==M[0]else start(raw,m,None)
    need(len(seen)==1 and len(pk)==15872 and not any(pk[8192:]),'group pass')
    extra=b''.join(x.to_bytes(3,'little',signed=True)for row in seen[0]for x in row[1:])
    return pk[:8192]+extra+pk[11276:]
def get(pk,q):
    v=d.zero102.SignedReceiver.ask(types.SimpleNamespace(packet=pk),q)
    if v.outcome=='YES':return v.outcome,v.words
    need(v.outcome=='IMPOSSIBLE','unresolved')
    p=512*(abs(q)-1)+256*(q>0)
    x=tuple(int.from_bytes(pk[i:i+63],'little',signed=True)for i in range(p+2,p+254,63))
    return v.outcome,aux.diagnostic(x,498 if pk[p+1]else 102,pk[p],pk,q)
def checkbound(g,q,x,f,m):
    l=[0]*4;u=[0]*4;d=e=0
    for k,c,t in g:
        a,b=second.weight(128*abs(q)+q*k)
        d+=c*a;e+=c*b
        for j,v in enumerate(t):
            l[j]+=min(v*a,v*b);u[j]+=max(v*a,v*b)
    for j,r in enumerate(x):
        need((l[j]<<f)>=max((r-2)*d,(r-2)*e) and (u[j]<<f)<=min((r+2)*d,(r+2)*e),'bound')
        need((m>>j)&1==all(t[j]==0 for k,c,t in g),'mask')
def normalized(raw):
    g=oracle.grouped(raw)
    def point(s):
        den=sum(c<<(31*(k*s+128))for k,c,t in g)
        return tuple(sorted(abs(Fraction(sum((t[j]>>126)<<(31*(k*s+128))for k,c,t in g),den))for j in range(4)))
    return min(point(1),point(-1))
def prior():
    known=set((P/'prior.txt').read_text().splitlines());functions=set()
    for seed in ['5895e30b4365b2c3becaa603bff292a6ce4f7012a7cad5aed206feae5d7bc7f3','50f62445976299ec269867fd5d5f42ed2374a7853813854afa1146caf16228a7','00'*32]:
        for _,_,raw,_ in generate.streams(bytes.fromhex(seed)):
            known.add(H(raw).hex());functions.add(normalized(raw))
    return known,functions
def tag(uid,packet,m):return H(b'EE34-SCALAR'+m.encode()+uid+packet)
def batch(seed,dev=False):
    old,fun=(set(),set()) if dev else prior()
    seen=set();grid=set();unique=set();log=[];checks=[];out=bytearray();counter=Counter();pairs={}
    for name,family,raw,order in generate.streams(seed):
        uid=H(raw);nrm=normalized(raw)
        need(uid.hex() not in seen,'repeat')
        seen.add(uid.hex());novel=nrm not in fun;first=nrm not in unique;unique.add(nrm)
        a,b=[setups(raw,m)for m in M];packet=H(b)
        need(a==b and len(a)==15872,'augmented packet')
        client=d.Client(raw,'DuetLocal')
        guard=client.packet
        need(a[:8192]+a[11276:]==guard[:8192]+guard[11276:] and eager.seal(raw)==guard,'packet')
        p,v=fees.setup(raw,'DuetLocal');e=eager_meter.measure(raw)
        need(p==guard and v['public_read']==83*e['public_reads'],'meter')
        val={};stats=Counter();g=second.groups(raw)
        for q in order:
            t=client.paid(q)
            x,f,m=t['box']
            r=get(b,q);label,w=r
            checkbound(g,q,x,f,m)
            gate2=gate.Meter(24576-t['credits'])
            if label=='IMPOSSIBLE':need(aux.diagnostic(x,f,m,b,q,gate2)==w,'diagnostic')
            need((label,w if label=='YES'else())==(t['outcome'],t['words']),'read')
            cost=t['credits']+gate2.credits
            need(not t['denied'] and cost<=24576 and t['attempts']<=10 and t['pages']+7*gate2.units['rom']<=15,'budget')
            truth=oracle.decide(raw,q)
            need(r==(truth['verdict'],tuple(int(z,16)for z in truth['words'].split()))and second.check(g,q,r)==label,'reference')
            val[q]=r
            stats.update({label:1,'gate':t['credits'],'diag':gate2.credits,'extra':gate2.units['rom'],'divs':t['units']['FloorDiv'],'attempts':t['attempts']})
            stats['peak']=max(cost,stats['peak'])
            checks.append(dict(name=name,q=q,result=label,words=truth['words'],oracle_bits=truth['bits'],fee=cost,F=f))
            pairs.setdefault(w,set()).add(label)
        rows=[val[q]for q in Q];grid.add(tuple(rows))
        line=dict(name=name,family=family,raw=uid.hex(),packet=packet.hex(),prior=int(uid.hex()in old),novel=int(novel),distinct=int(novel and first),eager=e['credits'],duet=v['setup'],rom=v['public_read'],scatter=v['radix'],**{k:stats[k]for k in 'YES IMPOSSIBLE gate diag extra divs attempts peak'.split()})
        for tier in T:
            x,pin,j=L.frame(uid,packet,M[1],rows,tier)
            need(L.parse(tag(uid,packet,M[1]),x,pin)==rows,'paired frame')
            for damaged in [tag(uid,packet,M[0]),tag(H(raw[10:]+raw[:10]),packet,M[1])]:
                try:L.parse(damaged,x,pin)
                except ValueError:counter['wrong_identity']+=1
                else:raise ValueError('identity')
            try:L.parse(x[8:40],x[:-1]+bytes([x[-1]^1]),pin)
            except ValueError:counter['bit_flip']+=1
            else:raise ValueError('mutation')
            if tier=='uniform':
                for w,z in j['costs'].items():
                    need(76+len(L.body(rows,w,[]))==z,'predicted')
            if tier in ('any','dyad'):
                cols,_=L.lanes(rows,tier)
                need(76+len(L.body(rows,255,cols))==j['costs'][255],'lane size')
            if tier=='any':out+=struct.pack('<H',len(x)+32)+x+pin
            line[tier]=j['size'];line[tier+'_mode']=j['width'];line[tier+'_segments']=j['segments'];line[tier+'_dp']=j['dp']
        need(line['any']<=line['dyad']<=line['uniform']<=line['flat'],'monotone')
        log.append(line)
        if dev and len(log)==3:break
    summary=dict(controls=counter,prior_size=len(old),grid_count=len(grid),both=sum(len(t)>1 for t in pairs.values()),reader={})
    for sub in ('all','novel','distinct'):
        rr=[t for t in log if sub=='all' or t[sub]]
        total={k:sum(t[k] for t in rr)for k in log[0]if isinstance(log[0][k],int)}
        total.update(n=len(rr),peak=max((t['peak']for t in rr),default=0),duet_gain=sum(t['duet']<t['eager']for t in rr),duet_loss=sum(t['duet']>t['eager']for t in rr),dyad_gain=sum(t['dyad']<t['uniform']for t in rr),any_gain=sum(t['any']<t['uniform']for t in rr),any_over_dyad=sum(t['any']<t['dyad']for t in rr))
        for k in ('eager','duet'):total[k+'_cold']=total[k]+total['gate']+total['diag']+1316
        total['numerical_reads']=len(rr)*(20480+32*512)+total['rom']+(3584+83)*total['extra']
        summary['reader'][sub]={k:v for k,v in total.items()if not k.endswith(('_mode','_segments'))}
    return {'summary.json':(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode(),'costs.csv':table(log),'calls.csv':table(checks),'frames.bin':bytes(out)}

