"""Finite integer certificates for all public phase constants and all paths."""
from pathlib import Path
import sys,json
from hashlib import sha256
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compact

H_PINS={
 'steps':'9dc08e7d4dbb22f3e23b2cb232256c31da883f81028fb7f7caaffb85f02f5332',
 'grid':'a135ba50f22d93f93f2b398ec4722bb9536581f9f1739912ea47f39023f669b7',
 'paired':'6e5f22d611ec3c28f723b5690540acfb2edb210d789998ffa0670413d3fdaa09',
}
MAG=range(1,17)
POS=sorted({i*j for i in MAG for j in range(1,129)})


def need(t,m):
    if not t:raise ArithmeticError(m)


def narrow(t):
    need(t.bit_length()<=1023,'wide result')
    return t


def product(x,y):
    need(max(x.bit_length(),y.bit_length())<=511,'multiplier')
    return narrow(x*y)


def small(x,n):
    # Shift-add wide x by small positive n without a wide multiplier.
    return narrow(sum(x<<i for i in range(n.bit_length())if n>>i&1))


def expand(a,b,digits):
    # Run bit-by-bit, never creating the full shifted dividend.
    x,a=divmod(a,b)
    for _ in range(digits):
        carry,a=divmod(narrow(a<<1),b)
        x=narrow((x<<1)+carry)
    return x


def exact_step(i,bits=656):
    # Exact degree-72 rational recurrence with half-open directed endpoints.
    n=d=p=1
    for j in range(1,73):
        p=product(p,i)
        d=small(d,j<<9)
        n=narrow(small(n,j<<9)+p)
    # Tail < the last included term, since successive ratios <=1/32.
    lo=expand(n,d,bits)
    hi=expand(narrow(n+p),d,bits)
    need(lo==hi,('step endpoints',i))
    return lo


def signed(t):
    # Different recurrence from both the compact grid and the positive seeds.
    # Remainder below 1 unit by exp(4)<64 and 4^129 64 2^352 < 129!.
    if t==0:return 1<<282
    lo=hi=1<<352
    for i in range(128,0,-1):
        u,v=sorted([product(lo,t),product(hi,t)])
        lo=narrow((1<<352)+u//(i<<9))
        hi=narrow((1<<352)-(-v//(i<<9)))
    a=(lo-1)>>70
    b=(hi+1)>>70
    need(a==b and a>0,('reference',t))
    return a


def seed_search(cs,bits):
    y=s=1<<bits
    for j in range(50,0,-1):
        y=s+y//(j<<9)
    half=bits//2
    c,d=divmod(y,1<<half)
    faults=[]
    guards=[]
    for j,expect in enumerate(cs,1):
        v=y>>(bits-656)
        if v!=expect:faults.append([j,v-expect])
        if (y+4*j)>>(bits-656)!=v:guards.append(j)
        a,b=divmod(y,1<<half)
        y=(product(a,c)+((product(a,d)+product(b,c)+(product(b,d)>>half))>>half))>>(bits%2)
    return dict(bits=bits,mismatches=faults,uncertified_by_uniform_guard=guards)


def survey(cs,values,bits,share):
    faults=[]
    live={}
    b=1<<bits
    for i,a in enumerate(cs,1):
        p=a>>(656-bits)
        neg=(1<<(2*bits))//(p+1)
        x=y=b
        for j in range(1,129):
            t=i*j
            if share and t in live:
                x,y=live[t]
            else:
                x=product(x,p)>>bits
                y=product(y,neg)>>bits
                if share:live[t]=x,y
            for sign,v in ((1,x),(-1,y)):
                err=(v>>(bits-250))-(values[t*sign]>>32)
                if err:faults.append([i,j,sign,t*sign,err])
    return dict(bits=bits,shared=share,count=len(faults),examples=faults[:4])


def uniform(values,bits):
    margins={'+':[], '-':[]}
    for t,z in values.items():
        if not t:continue
        full=z>>(282-bits)
        floor=z>>32
        tol=(2*t-1)*(1+(full>>bits)) if t>0 else -3*t
        slack=full-(floor<<(bits-250))-tol
        margins['+'if t>0 else'-'].append((slack,t))
    return dict(bits=bits,minimum_slack={k:min(v)for k,v in margins.items()},
                undecided=sum(s<0 for v in margins.values()for s,t in v))


def previous(values,cs):
    # Reproduce the exact legacy ROM digest in sections. No full image stored.
    ranks={t:i for i,t in enumerate(POS)}
    h=sha256()
    for k in range(1,129):
        for p in MAG:h.update(ranks[k*p].to_bytes(2,'little'))
    for t in POS:
        a,b=values[t]>>32,values[-t]>>32
        h.update((a+b).to_bytes(32,'little'))
        h.update((a-b).to_bytes(32,'little'))
    for v in cs:h.update(v.to_bytes(83,'little'))
    h.update(bytes(69410-66608))
    h.update((cs[0]>>176).to_bytes(61,'little'))
    h.update(bytes(69649-69471))
    return h.hexdigest()


def calculate():
    need(len(POS)==956,'products')
    need(sum(i.bit_length()-1 for i in range(1,130))>616,'reference tail')
    # 2 * 2^(668-9*51) < 51! controls the Horner tail.
    f=1
    for i in range(1,52):f=product(i,f)
    need((1<<210)<f,'seed tail')
    cs=tuple(exact_step(i)for i in MAG)
    need(cs==compact.steps(),'direct high proof')
    seed=compact._seed()
    need(seed<=exact_step(1,668)<=seed+1,'seed enclosure')
    gaps=[(((1<<12)-(a%4096)-4*j),j)for j,a in enumerate(compact._ladder(),1)]
    need(min(gaps)[0]>0,'high guard')
    values={i:signed(i)for i in [0,*POS,*(-j for j in POS)]}
    variants=[uniform(values,k)for k in range(268,277)]
    need(next(d['bits']for d in variants if not d['undecided'])==274,'any path')
    summary={}
    for shared in (False,True):
        h=sha256()
        for m,z in compact.rows(cs,shared=shared):
            if not shared:need(z==compact.row(m,cs[m-1]),'direct API')
            need(z==tuple(values[m*j]>>32 for j in range(-128,129)),'signed row')
            for x in z:h.update(x.to_bytes(32,'little'))
        summary[str(shared)]=h.hexdigest()
        need(h.hexdigest()==H_PINS['grid'],'row hash')
    steps_hash=sha256(compact.step_bytes()).hexdigest()
    pair_hash=previous(values,cs)
    need(steps_hash==H_PINS['steps']and pair_hash==H_PINS['paired'],'legacy pins')
    return dict(status='PASS',signed_products=len(values),slots=32*257,rows=summary,
                high=steps_hash,prior_paired=pair_hash,min_Q668_upper_gap=min(gaps),
                seed_trials=[seed_search(cs,i)for i in range(656,669)],
                floor_trials=[survey(cs,values,i,k) for i in range(264,277)for k in (False,True)],
                order_independent=variants)


if __name__=='__main__':print(json.dumps(calculate(),sort_keys=True,indent=2))
