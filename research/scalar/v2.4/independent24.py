"""Read-only A13 physical-input and enclosure audit. No project imports."""
from collections import Counter, defaultdict
from decimal import Decimal, Context, ROUND_HALF_EVEN
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import csv,json,lzma,struct

BASE=Path(__file__).resolve().parent
OBS=BASE/'measured'
T=10**106
U=1<<133
Q=1<<192
CTX=Context(prec=112,rounding=ROUND_HALF_EVEN)


def need(x,reason):
    if not x:
        raise ArithmeticError(reason)


@lru_cache(None)
def weight(t):
    # Decimal.exp rounds to nearest at 112 digits. For |x|<=4, exp(x)<100.
    # Thus the scaled absolute error is <= 5e-5 ticks before integer rounding.
    need(-2048<=t<=2048,'exponent range')
    d=CTX.divide(Decimal(t),Decimal(512))
    w=CTX.scaleb(CTX.exp(d),Decimal(106))
    return int(CTX.to_integral_value(w)),int(t!=0)


def decode(w):
    need(type(w) is int and 0<=w<65536 and (w&32767)<32640,'finite BF16 word')
    e,f=divmod(w&32767,128)
    v=f if not e else (128+f)<<(e-1)
    return -v if w>=32768 else v


def n2(bound):
    a=b=0
    for l,h in bound:
        a+=0 if l<=0<=h else min(l*l,h*h)
        b+=max(l*l,h*h)
    return a,b


def enclose(rows,q,z):
    # n and four signed V sums in raw integer ticks. The four additional
    # columns integrate exact signed delivery residuals before rounding.
    center=[0]*9
    radius=[0]*9
    for k,c in rows.items():
        w,r=weight(q*k)
        coeff=c+[U*v-128*c[0]*a for v,a in zip(c[1:],z,strict=True)]
        for j,t in enumerate(coeff):
            center[j]+=w*t
            radius[j]+=r*abs(t)
    return [(v-r,v+r) for v,r in zip(center,radius,strict=True)]


def check_box(box,z,words):
    need(len(box)==5 and all(len(b)==2 and all(type(i) is int for i in b)
        and b[0]<=b[1] for b in box) and box[0][0]>0,'box dimensions or order')
    den=128*sum(box[0])
    for b,w,u in zip(box[1:],words,z,strict=True):
        t=sum(b)
        k=w&32767
        need(w==0 or (k>0 and (t<0)==(w>=32768)),'word sign')
        need(k<=0x3f80,'unit cube')
        num=min(U*abs(t),den*U)
        dist=abs(num-den*abs(u))
        for j in (k-1,k+1):
            if j>=0:
                alt=abs(num-den*decode(j))
                need(dist<alt or (dist==alt and k%2==0),'nearest midpoint')
    for d,*n in product(*box):
        left=sum((U*b-128*d*v)**2 for b,v in zip(n,z,strict=True))
        right=U**2*sum(t*t for t in n)
        need(100*left<=right,'actual word at box corner')


def verify(agg,q,r,event):
    need(0<abs(q)<=16 and type(q) is int,'query domain')
    need(event['status']=='YES' and event['reason']=='root' and event['attempts']==1
         and event['visits']==[1] and not event['opens'] and event['denied'] is None,'route')
    tr,=event['trace']
    words=event['words']
    need(len(words)==4 and tr['bits']==192 and tr['action']=='poly' and tr['ok'] is True
         and tr['verdict']=='YES' and words==tr['words'],'trace')
    need(r['yes']=='1' and r['stage']=='root' and r['visits']=='1' and r['pages']=='0'
         and r['attempts']=='1' and r['gates']=='1'
         and r['words']==' '.join('%04x'%w for w in words)
         and int(r['credits'])==event['credits']==tr['cost']<=24576,'ledger vote')
    z=[decode(w)for w in words]
    box=tr['box']
    check_box(box,z,words)
    enc=enclose(agg,q,z)
    need(enc[0][0]>0,'physical denominator')
    for (a,b),(l,h) in zip(box,enc[:5],strict=True):
        need(a*T<=l*Q<=h*Q<=b*T,'containment')
    nlo,nhi=n2(enc[1:5])
    _,ehi=n2(enc[5:])
    zero=all(not any(v[1:])for v in agg.values())
    need(int(r['zero'])==int(zero),'zero classification')
    need((zero and nhi==0 and not any(z)) or nlo>0,'significant signal')
    need(100*ehi<=U**2*nlo,'inclusive 1/10')
    upper=tr['upper']
    need(0<=upper and float(r['upper'])==upper,'bound join')
    p,d=upper.as_integer_ratio()
    return zero, d*d*ehi<=p*p*U**2*nlo


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def run():
    parts=[lzma.decompress((BASE/'old/inputs.bin.xz').read_bytes()),(BASE/'parent.raw').read_bytes(),
           (OBS/'supplement.bin').read_bytes()]
    need([len(t) for t in parts]==[20480*j for j in (224,64,128)],'physical streams')
    buf=b''.join(parts)
    data={}
    for i,b in enumerate(read(OBS/'builds.csv')):
        k=b['panel'],b['name']
        need(k not in data,'duplicate stream')
        raw=buf[i*20480:(i+1)*20480]
        need(sha256(raw).hexdigest()==b['raw'],'stream hash')
        rows=list(struct.iter_unpack('<5h',raw))
        need(len(rows)==2048 and all(min(x)>=-128 and max(x)<=128 for x in rows),'ticks')
        need(sha256(b''.join(struct.pack('<5h',*x)for x in sorted(rows))).hexdigest()
             ==b['multiset'],'multiset hash')
        agg=defaultdict(lambda:[0]*5)
        for h,*v in rows:
            u=agg[h]
            u[0]+=1
            for j,t in enumerate(v,1):
                u[j]+=t
        need(len(agg)==int(b['keys']),'key count')
        data[k]=b,agg
    need(len(data)==416,'stream count')
    ledger={}
    for row in read(OBS/'ledger.csv'):
        if row['method']!='A13':
            continue
        key=(row['panel'],row['name'],int(row['q']))
        need(key not in ledger,'duplicate query')
        ledger[key]=row
    need(len(ledger)==1664,'A13 row count')
    fields=('panel','name','family','m','raw','keys')
    C=Counter()
    P=Counter()
    counts=Counter()
    identity=sha256()
    upper_holds=[]
    with lzma.open(OBS/'proofs.xz','rb') as f:
        for line in f:
            a=json.loads(line)
            if a['method']!='A13':
                continue
            k=a['panel'],a['name']
            q=a['q']
            b,agg=data[k]
            r=ledger.pop((*k,q))
            need(all(str(a[t])==r[t]==b[t] for t in fields)
                 and b['A13']==a['tree']==r['tree'],'stream and tree binding')
            zero,upper_ok=verify(agg,q,r,a['event'])
            if not upper_ok:
                upper_holds.append([*k,q])
            counts[k]+=1
            P[k[0]]+=1
            C['yes']+=1
            C['zero']+=int(zero)
            C['upper_proved']+=int(upper_ok)
            C['corners']+=32
            C['coordinates']+=4
            C['enclosures']+=5
            identity.update(sha256(line).digest())
    need(not ledger and set(counts)==set(data) and set(counts.values())=={4},'request closure')
    return dict(physical_streams=len(data),physical_sha256=sha256(buf).hexdigest(),
                ordered_A13_line_digest=identity.hexdigest(),panels=dict(P),
                checks=dict(C),upper_unsettled=upper_holds,
                status='PASS' if not upper_holds else 'CHECK_BOUND')
if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
