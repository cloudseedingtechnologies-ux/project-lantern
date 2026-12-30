"""Adversarial direct comparison of the two grouped Meridian backends.

Offline CPU only. No pre-existing experiments or data files as inputs.
"""
from pathlib import Path
from collections import Counter
import json,sys,hashlib,operator,itertools
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'meridian12'))
import fast
x,sc,ck,spec=fast.x,fast.sc,fast.ck,fast.reach.spec
PINS={
'meridian12/fast.py':'0b8a5f10e729b5698ea5f8f71d63c3586a30945059375a3c91aaa40534db9c75',
'meridian12/sign12.py':'c4299f703fbd97c99ef893313228b86fe141c0dc498ac49be774c43902888124',
'meridian12/reader12.py':'c1a8d3917f96876f66188fe75089464978563ccc1ea90bc291eebc22e49fc707',
'meridian12/arc.py':'72f865f7f38865609ac1562f41f487de80a0b75a67f76111514293c5bf837cdc',
'meridian12/affine.py':'99ca214789213fce97f8aa8316be4a6eb0447d695dc4974d687a74a93bc41567',
'horizon_fix/compact.py':'6321d3a7a2b83255656decdaa2b7b9b1d4da0d32c85708c5fe5f22c9c8e6975a',
'horizon_fix/reach.py':'17b1685e2bb7443a12c7f47ae85dd6594188dfd930c21c8178cadb01f0ef3d85',
'horizon_fix/scatter.py':'5dee7f60bf9ead45b5e8fd682d526a0ce527be88d803258ca5e4cefa97c7a2be',
'horizon_fix/spectrum.py':'8d12f11edf92e5d5223b8b779bfd9a1295b9b827e5ba4e89e527cb9ac5fa259d',
'demand6/charge_gate.py':'adb77d169b8234faecee1ed91d7c33cdc39b6101ce92c46ae1cda0c985b40b66',
'orbit9/powers.py':'583a538544a4c398390b1688d90f9a05a9b6db4e6bf8c061b7cc93b479fdc8f5'}
def need(ok,msg):
    if not ok:raise ArithmeticError(msg)
def sha(z):return hashlib.sha256(z).hexdigest()
def data(z):return json.dumps(z,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def update(h,z):h.update(data(z)+b'\n')
for f,k in PINS.items():need(sha((R/f).read_bytes())==k,'pin '+f)
BANK=spec.public()
TARIFF=dict(Add=1,Sub=1,USub=1,Mult=2,FloorDiv=8,RShift=1,LShift=1,BitAnd=1,abs=1,
         min=1,max=1,bit_length=1,Compare=1,isqrt=64,rom=4,wide=2)
need(fast.price==TARIFF,'prices')
def quote(c):return sum(TARIFF[k]*v for k,v in c.items())
def oracle_factor(i):
    bank=BANK[2]
    hi=bank[83*i:83*i+83]
    lo=bank[83*129+2*i:83*129+2*i+2]
    return (int.from_bytes(hi,'little')<<16)+int.from_bytes(lo,'little')
W=tuple(map(oracle_factor,range(129)))
def proof(groups,f,policy):
    # Independently recompose the retained weights, without using the reader
    # or its limb lookup. Count occupied lanes from each whole value column.
    n=len(groups)
    ids=set();weights=[];aux=0
    for s,co in groups:
        h,q=divmod(s,64)
        h+=32;q+=65
        ids.update((h,q))
        u=W[h];v=W[q]
        if f==105:y=(u>>429)*(v>>429)
        elif f==348:y=((u>>176)*(v>>176))>>506
        else:
            a,b=divmod(u,1<<424);c,d=divmod(v,1<<248)
            y=a*c+(a*d>>248)+(c*b>>424)
            aux+=int(c.bit_length()+b.bit_length()>511)+int((c*b).bit_length()>511)
        weights.append(y)
    columns=tuple(zip(*(v for _,v in groups)))
    res=[sum(w*t for w,t in zip(weights,col,strict=True))for col in columns]
    hit=[any(col)for col in columns[1:]]
    tests=0;slots=n
    for rule,col in zip(policy,columns[1:],strict=True):
        nz=[j for j,t in enumerate(col)if t]
        if rule==2:need(not nz,'silent lane')
        elif rule==1:tests+=n;slots+=len(nz)
        elif not nz:tests+=n
        else:tests+=nz[0]+1;slots+=n-nz[0]
    if f==105:
        u={i//2 for i in ids};loads=len(u);size=64*len(u)-32*int(64 in u)
    elif f==348:loads=len(ids);size=63*loads
    else:
        lo={i//33 for i in ids};loads=len(ids)+len(lo)
        size=83*len(ids)+66*len(lo)-6*int(3 in lo)
    bill=Counter(rom=loads,Compare=tests)
    if f==532:
        # The final wide addition depends on the *unreduced* high sum.
        wide=0
        for col in columns:
            upper=sum(((((W[(s>>6)+32]>>424)*(W[(s&63)+65]>>248))>>336)*z)for (s,_),z in zip(groups,col))
            wide+=int((upper<<336).bit_length()>511)
        bill.update(Mult=3*n+2*slots,Add=2*n+2*slots+5,RShift=4*n,BitAnd=2*n,LShift=5,wide=3*n+aux+wide)
    else:
        m=int(f==348)
        bill.update(Mult=n+slots,Add=slots,RShift=n*(1+m),BitAnd=n,wide=2*n*m)
    return res,hit,bill,size,loads,aux
def sums(groups,f,policy):
    out=[]
    for fun in (sc.sums,fast.sums):
        m=spec.Meter(1000000);rom=spec.Reader(BANK,m)
        t,h=fun(m.op,groups,rom,f,policy)
        out.append((t,h,m.units,rom.size,rom.count,m.credits,m.width,m.mul_width))
    need(out[0]==out[1],('trace',f,groups[0],out))
    z=out[0]
    p=proof(groups,f,policy)
    need(z[:5]==p[:5]and quote(p[2])==z[5],('oracle',groups[0],f,z,p))
    return z
def weight_test():
    cases={};h=hashlib.sha256();aux=Counter()
    for f in (105,348,532):
        peak=[0]*3
        for s in range(-2048,2049):
            # Actual coordinate extremes at every address including -128*2048.
            groups=[(s,(2048,-262144,262144,0,0))]
            value=sums(groups,f,(0,0,1,2))
            if f==532:aux[value[2]['wide']-3]+=1
            peak=list(map(max,peak,value[-3:]))
            update(h,[s,f,*value])
        cases[f]=dict(max_credits=peak[0],max_width=peak[1],max_multiplier=peak[2])
    # Empty and active sparse lanes, repeated factor accesses, late hits and
    # exact cancellation. These 191-bin tests vary lane masks independently.
    probes=0
    for f in (105,348,532):
        for policy in itertools.product(range(3),repeat=4):
            a=[]
            for i in range(191):
                s=(-2048,2048,-1,0,64,-64,63,-65,1)[i]if i<9 else i+117
                c=1858 if i==190 else 1
                vs=[c,0 if i<190 else 128*c,128-i%257,(-128)*c if i%2 else 0,0]
                for j,v in enumerate(policy):
                    if v==2:vs[j+1]=0
                a.append((s,vs))
            update(h,sums(a,f,policy));probes+=1
    return dict(layers=cases,wider_cross=aux,scores=4097,policies=probes,trace=h.hexdigest())

def reserves():
    ops={'LtE':operator.le,'Mult':operator.mul,'Add':operator.add}
    def op(k,a,b):return ops[k](a,b)
    h=hashlib.sha256();num=Counter();maxima=Counter();caps=Counter()
    for j in range(1,1025):
        for p in range(1,j+1):
            plan,cross=sc.reserve(op,j,p,'Lift')
            label='/'.join(map(str,plan))+('+'if cross else '')
            bare=7*j-5*p+sum({105:19,348:24,532:54}[f]*p for f in plan)+20*p*cross
            fixed={(105,):1100,(348,):1250,(532,):2050,(105,348):2200,(105,532):3000}[plan]
            # Conservative overhead through the final grouped debit only.
            pre=197+sum({105:264,348:520,532:536}[f]for f in plan)+400*(len(plan)-1)
            need(bare+pre<=bare+fixed<=ck.CAP,'protected')
            num[label]+=1;maxima[label]=max(maxima[label],bare+pre)
            caps[label]=max(caps[label],bare+fixed)
            h.update(bytes((len(plan),plan[-1]//10,int(cross)))+(bare+pre).to_bytes(2,'little'))
    need(sum(num.values())==524800 and '105/348+'not in num,'reserve count')
    return dict(pairs=sum(num.values()),cases=num,max_bulk=maxima,ceiling=caps,trace=h.hexdigest())

if __name__=='__main__':
    print(json.dumps(dict(inputs=PINS,weights=weight_test(),dispatch=reserves()),sort_keys=True,indent=2))
