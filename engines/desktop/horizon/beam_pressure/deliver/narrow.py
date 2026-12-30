"""Standalone diagnostic for single F105 plans. Unchanged packet, source and tariff.
No installation, patch, monkeypatch, command registration or release integration.
"""
from pathlib import Path
import sys,json,hashlib,math
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mirror import r,check,digest,quote,spec,sc,CAP,controls
from shapes import raw_shapes

def verify_floors():
    # Scale by 193! * 512^192, so the uniform degree-192 Taylor remainder
    # <= exp(4)*4^193/193! is represented by a single integer.
    scale=math.factorial(193)<<(9*192)
    err=(55*4**193)<<(9*192)
    cs=[scale//(math.factorial(i)<<(9*i))for i in range(193)]
    rom=spec.Reader(spec.public(),None);checked=0
    for slot,s in enumerate([64*i for i in range(-32,33)]+list(range(64))):
        y=0
        for c in reversed(cs):y=y*s+c
        e=err if s else 0
        for bits in (243,252):
            lo=((y-e)<<bits)//scale;hi=((y+e)<<bits)//scale
            rom.start(105 if bits==243 else 348)
            val=rom.near(slot)if bits==243 else rom.medium(slot)>>244
            check(lo==val==hi,('floor',slot,bits))
            checked+=1
    return checked

def grouped(op,bins,rom,mask):
    # Same order and policy as the low stage. First access truncates a
    # Q496 factor directly from the medium bank and bills a shift.
    rom.start(348);factors=rom.entries
    def get(i):
        if i not in factors:factors[i]=op('RShift',rom.medium(i),244)
        return factors[i]
    t=[0]*5;hit=[True]+[False]*4;policy=[0,*mask]
    for s,co in bins:
        h=op('RShift',s,6)+32
        i=op('BitAnd',s,63)+65
        w=op('RShift',op('Mult',get(h),get(i)),18)
        for j,v in enumerate(co):
            if policy[j]==2:continue
            if policy[j]==1 or not hit[j]:
                if op('Eq',v,0):continue
                hit[j]=True
            t[j]=op('Add',t[j],op('Mult',w,v))
    return t,hit[1:]

def margin(op,t,hit,B):
    # Only after a small subnormal overlap. Prove nearest before exclusion.
    d=t[0];A=op('LShift',B,133)
    safe=op('Mult',160,B)
    lerr=op('Add',op('Mult',9,A),safe)
    rerr=op('Add',op('Mult',11,A),safe)
    twice=op('LShift',d,1)
    contact=op('Add',op('LShift',A,1),op('Mult',33,B))
    pad=op('Mult',lerr,rerr)
    prol=bound=0;words=[];ambiguous=False
    for v,live in zip(t[1:],hit):
        u=op('LShift',v,126)
        k=op('FloorDiv',op('Add',op('LShift',u,1),d),twice)
        size=op('abs',k)
        if op('Gt',size,16):return 'HOLD',(),None
        kd=op('Mult',k,d)
        delta=op('abs',op('Sub',u,kd))
        if op('GtE',op('Add',op('LShift',delta,1),contact),d):return 'HOLD',(),None
        if live and op('Eq',k,0) and op('LtE',op('abs',u),A):ambiguous=True
        words.append(op('Add',size,32768)if op('Lt',u,0)else size)
        c=op('Mult',10,kd)
        L=op('Sub',c,op('Mult',9,u));R=op('Sub',op('Mult',11,u),c)
        prol=op('Add',prol,op('Mult',L,R))
        part=op('Add',op('Mult',lerr,op('abs',R)),op('Mult',rerr,op('abs',L)))
        bound=op('Add',bound,op('Add',part,pad))
    note=(prol,bound)
    if op('GtE',prol,bound) and not ambiguous:return 'YES',tuple(words),note
    if op('Lt',prol,op('USub',bound)):return 'IMPOSSIBLE',(),note
    return 'HOLD',(),note

def probe(obj,a,b,bits,cap=CAP):
    # Diagnostic only. Select one branch in advance, with no extra trial.
    check(obj.route=='Beam'and bits in (243,252),'probe')
    s=obj.state
    m=r.Meter(cap);op=m.op
    if (s.packet[7]>>3) or s.fixed==15:
        check(r.arc.direct(m,s,a,b)is None,'direct path')
    bank=spec.Reader(spec.public(),m)
    live=[0]+[j+1 for j,t in enumerate(s.counts)if op('NotEq',t,0)]
    bins=sc.project(op,s.packet,s.n,a,b,bank)
    p=len(bins)
    levels,_,upper=r.choose(op,s.n,p,len(live))
    check(levels==(105,),'low-only probe')
    policy=sc.classes(op,s.counts,p,True)
    if bits==252:t,hit=grouped(op,bins,bank,policy)
    else:t,hit=sc.sums(op,bins,bank,105,policy)
    if any(hit):
        vals=sc.centers(op,t,105)
        guard=[k and not s.fixed&(1<<j)for j,k in enumerate(hit)]
        y,w,route,risk=sc.decide(op,vals,105,guard,True)
    else:y,w,route,risk='YES',(0,0,0,0),'zero',0
    q=m.credits;note=None
    if y=='HOLD':
        if bits==252:
            # B > (D+2^498)/2^252 in Q486 denominator units.
            B=op('Add',op('Add',op('RShift',t[0],252),op('LShift',1,246)),1)
        elif all(op('LtE',v,511)for v,_ in bins):
            # Uniform centered remainder <=2^244, after a common rescaling.
            B=op('LShift',1,255)
        else:B=None
        if B is not None:y,w,note=margin(op,t,hit,B)
    cost=m.credits-q
    if risk and s.packet[7]>>3:
        if not op('Gt',m.credits,23976):w,risk,_=r.arc.refine(op,s.packet,a,b,105,vals,w,risk)
    check(m.credits<=CAP and quote(m.units)==m.credits and m.denied is None,'fee')
    check(m.width<=1023 and m.mul_width<=511,'width')
    return dict(bits=bits,decision=y,words=w,risk=risk,initial=route,margin=note,base=q,
                supplement=cost,credits=m.credits,width=m.width,mult=m.mul_width,units=m.units,
                loads=bank.count,public_reads=bank.size)
def run():
    hp=Path(__file__).parent
    truth=json.loads((hp/'exact.json').read_text())
    prior=json.loads((hp/'pressure.json').read_text())['rows']
    result={};stats=Counter();maxes=Counter()
    for name,raw,(a,b),expected in raw_shapes():
        old=prior[name]['call']
        if old['plan']!=[105]:continue
        ref=truth[name]
        check(ref['verdict']==expected and ref['wire']==digest(raw),'pin')
        obj=r.make(raw,1)
        check(r.receipt(obj)==old['binding'],'binding')
        result[name]={}
        for f in (243,252):
            y=probe(obj,a,b,f)
            if f==243:check(y['base']==old['credits']-old['extra'],'frozen debit')
            if y['decision']=='YES':
                check(list(y['words'])==ref['nearest'] and not y['risk'],('word',name,y,ref))
            check(y['decision']in (expected,'HOLD'),('truth',name,f,y))
            check(old['decision']=='HOLD' or old['decision']==y['decision'],'lost')
            try:probe(obj,a,b,f,y['credits']-1)
            except r.Stop:pass
            else:raise ArithmeticError('one-credit bypass')
            check(y==probe(obj,a,b,f,y['credits']),'cap edge')
            k=str(f)+'_'
            stats[k+old['decision']+'->'+y['decision']]+=1
            for tag in ('credits','base','supplement','width','mult','loads','public_reads'):
                maxes[k+tag]=max(maxes[k+tag],y[tag])
            result[name][str(f)]=y
    return dict(rows=result,stats=stats,maximum=maxes,floors_checked=verify_floors())
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
