"""Additional physical banks. Replay after physical.py, no inputs from its output."""
from pathlib import Path
import hashlib,os,sys,json,argparse
from functools import lru_cache
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from physical import A,TMAX,read,schedule,route,order,bank,need,js,sha,Log,config
import generators as g

def seed():
    d=json.loads((HERE/'seed.json').read_bytes())
    need(d['pins']=={p:sha((HERE/p).read_bytes()) for p in ('generators.py','physical.py')},'frozen generator')
    s=bytes.fromhex(d['seed']);need(len(s)==32,'single seed')
    return s
def sgn(v):
    return int(v>0)-int(v<0)
def wide(v):
    x,y,z=v
    need(0<=y<1<<1600 and 0<=z<1<<1600,'limb')
    return (x<<3200)+(y<<1600)+z
@lru_cache(maxsize=1024)
def centered_coeff(a,k):
    # Construct the complete shifted Taylor basis, without clipping or parity lists.
    ell,degree=order(a)
    raw=[]
    for i in range(-6,7):
        u=i*a
        v=w=1
        for j in range(1,degree+1):
            w*=u
            v=((v*j)<<k)+w
        raw.append(v)
    return raw,(1<<((degree+1)*ell-degree.bit_length()+1))
def series(f,t):
    if route(t) is None:return None
    a,k=route(t)
    basis,factor=centered_coeff(a,k)
    v=sum(v*c for v,c in zip(basis,f))
    tau=sum(map(abs,f))*factor
    return a,k,max(-(1<<2250),min(1<<2250,v)),tau,sgn(v)*int(abs(v)<<k>tau)
@lru_cache(maxsize=1024)
def weights(t):
    # For |t| <= 2^86, 12|t|/A < 2^-59. Take terms through order 145.
    need(t<=1<<86,'power proof domain')
    S=1<<8192
    out=[]
    for j in range(13):
        q=j*t
        if q==0:
            out.append((S,S));continue
        term=total=S
        for r in range(1,146):
            term=(term*q)//(A*r)
            total+=term
        # The inherited loss of each term is <2, tail after 145 <1 scaled unit.
        out.append((total,total+291))
    return out
def interval(f,t):
    v=w=0
    for c,(x,y) in zip(f,weights(abs(t))):
        v+=min(c*x,c*y)
        w+=max(c*x,c*y)
    return v,w
def evidence(b,t,z,oracle,ref):
    w,status,sig,near,lo,hi,f,bits,rule,pen,proof=z
    need(status in ('YES','NO','HOLD') and len(w)==64,'format')
    nearest=tuple(oracle['words'])
    need(not near or w==nearest,'false nearest')
    if status=='YES':
        need(oracle['feasible'],'false accept')
        if w!=nearest:need(ref.solve(b,t,w)['delivered_pass'],'wrong delivery')
    if status=='NO':need(not oracle['feasible'],'false exclusion')
    d,*n=zip(*(b if t>=0 else b[::-1]))
    need(f==ref.residual_margin(n,d,tuple(map(ref.units,w))),'coordinate margin')
    left,right=interval(f,t)
    lower,upper=map(wide,(lo,hi))
    need(bits==400 and lower<<3392<=left<=right<=upper<<3392,'4800-bit interval')
    need(sig==('ZERO' if lower==upper==0 else 'POS' if lower>0 else 'NEG' if upper<0 else 'OPEN'),'interval status')
    need(series(f,t)==proof,'centered Taylor certificate')
    exact=1 if left>0 else -1 if right<0 else 0 if left==right==0 else None
    need(exact is not None,'8192-bit sign')
    if proof:
        need(not proof[-1] or proof[-1]==exact,'Taylor sign')
    if w==nearest:
        need(oracle['feasible']==(exact>=0) and oracle['equality']==(exact==0),'oracle sign')
    return exact
def run(o):
    rd,stream,ref,img,table=read(o.base,o.intervals)
    slots,_,coverage=schedule(rd,table)
    s=seed()
    counts={};cases=Counter();focus={};record=Log(o.rows)
    inside=g.places(slots)
    outside=g.outside(slots)
    ticks=[0]+[t*sign for t in inside+outside for sign in (-1,1)]
    def case(tag,t,rows,b,stage,p=None):
        q=ref.solve(b,t)
        exact=int(q['feasible'] and not q['equality'])-int(not q['feasible'])
        if stage=='designed':
            words,want,ties,zero=g.target(tag,t)
            need(tuple(q['words'])==words and exact==want and len(q['proof']['ties'])==ties and q['zero']==zero,
                 ('analytic reference',tag,t))
        if p:
            need(not q['feasible'] and q['words']==[1]+[0]*63,'contact truth')
            oriented=b if t>=0 else b[::-1]
            need(all(11*r[1]==10*r[0] and r[2]==c and not any(r[3:])for r,c in zip(oriented,p)),'pole identity')
        vote=rd.decide(b,t,img)
        actual=evidence(b,t,vote,q,ref)
        w,status,sig,near,lo,hi,f,bits,rule,pen,proof=vote
        member=t==0 or abs(t) in slots
        if member:need(status!='HOLD' and near and list(w)==q['words'],'covered verdict')
        where='covered' if member else 'outside'
        cells=counts.setdefault(stage+'_'+where,Counter())
        for x in (status,'rule_'+rule,'cases','interval_'+sig,'possible' if q['feasible'] else 'impossible'):
            cells[x]+=1
        cells['nonnearest']+=int(list(w)!=q['words'])
        cells['equalities']+=int(q['equality']);cells['zero']+=int(q['zero'])
        cells['ties']+=len(q['proof']['ties']);cells['words']+=64
        cells['delivered_words']+=64*int(status=='YES')
        cells['correct_nearest_claims']+=int(near and list(w)==q['words'])
        if status=='HOLD':cells['held_feasible']+=int(q['feasible'])
        if stage=='pole':
            focus[tag+('_plus' if t>0 else '_minus')]=dict(T=t,member=member,oracle_bits=q['bits'],tokens=sum(r[3] for r in rows),
                decision=status,interval=sig,rule=rule,series=proof[-1],proposal_sha256=sha(js(w)))
        if stage=='designed' and abs(t)==4177:cases[f'first_omission_{status}']+=1
        cases[stage]+=1;cases[status]+=1
        record.add(dict(tag=tag,T=t,rows=sha(js(rows)),bank=sha(js(b)),stage=stage,member=member,
             words=''.join('%04x'%r for r in w),decision=status,rule=rule,interval=sig,series=None if proof is None else proof[-1],
             true=exact,actual=actual,nearest_flag=near,nearest=''.join('%04x'%r for r in q['words']),zero=q['zero'],
             ties=len(q['proof']['ties']),oracle_bits=q['bits'],oracle_digest=sha(js(q)),vote_digest=sha(js(vote))))
        return vote,q
    examples=[]
    for tag,rows in g.fixed():
        b=bank(rows,stream,ref)
        for t in ticks:
            v,q=case(tag,t,rows,b,'designed')
            if t==4176 and tag.startswith('d12_'):
                examples.append((b,t,v,q))
    for tag,t,rows in g.mixed(s,slots):
        b=bank(rows,stream,ref)
        case(tag,t,rows,b,'mixed')
        opposite=[[e,6-j,w,c]for e,j,w,c in reversed(rows)]
        other=bank(opposite,stream,ref)
        need(other==tuple(reversed(b)),'reflection')
        case(tag,-t,opposite,other,'reflected')
    for tag,t,rows,p in g.contacts():
        b=bank(rows,stream,ref)
        case(tag,t,rows,b,'pole',p)
    def reject(fn,c):
        try:fn()
        except (ArithmeticError,ValueError):return c
        raise ValueError('alteration survived '+c)
    controls=[]
    for b,t,v,q in examples:
        changed=list(v)
        changed[1]='NO' if v[1]=='YES' else 'YES'
        controls.append(reject(lambda:evidence(b,t,changed,q,ref),'reversed label'))
        changed=list(v);changed[0]=(v[0][0]^1,*v[0][1:])
        controls.append(reject(lambda:evidence(b,t,changed,q,ref),'altered word'))
        changed=list(v);changed[-1]=None
        controls.append(reject(lambda:evidence(b,t,changed,q,ref),'missing proof'))
        changed=list(v);changed[4]=(1,0,0);changed[5]=(0,0,0)
        controls.append(reject(lambda:evidence(b,t,changed,q,ref),'inverted interval'))
    for row in [[0,7,[0]*64,1],[1,0,[0]*64,1],[-145,0,[0]*64,1],[0,0,[0]*63,1],
                [0,0,[0x3f81]*64,1],[0,0,[0x7f80]*64,1],[0,0,[0x7fc0]*64,1],[0,0,[0]*64,65537]]:
        for fn in (stream.build,ref.make_bank):
            controls.append(reject(lambda:fn([row]),'illegal stream'))
    return dict(status='PASS',records=record.close(),coverage=coverage,counts=counts,cases=cases,
        designed_nonnegative=[0]+inside,designed_extra_positive=outside,contacts=focus,mutation_rejections=Counter(controls),
        seed=s.hex(),generator_sha256=sha((HERE/'generators.py').read_bytes()),reader_pins=__import__('physical').PINS)
if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__);config(p)
    print(json.dumps(run(p.parse_args()),sort_keys=True,indent=2))
