"""Physical seven-bin controls for a fixed proof coverage set. No search or network."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, sys, gzip
from collections import Counter
from math import comb, gcd
ROOT=Path(__file__).resolve().parents[1]
PINS={
    "post/centered.py":"085f0c4ec8e52291e01ce11514787c95c9fa97344fa4c2c327a9522c23783707",
    "scripts/desktop.py":"c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250",
    "scripts/geometry.py":"25ae6f047209ba224cdae8ae77bbcb73c48f3e4411ede88054ccfd4b23fd4a8a",
    "scripts/limbs.py":"78a2175a24437381415c8d88f20fa27e4bd1e249062571c1f799b5b3acc50f73",
    "scripts/series.bin":"b6eb810dae68c3a1f0e2d6a3afc500aa2a03ff6ea3969ad1f970d7bda4eac5d6",
    "scripts/series.py":"25fb26fb57f7c69eb67262e1f7d2cdd76b8cfee37a392c16c8f817686905856f",
    "scripts/stream.py":"3cf6cdfeaf1e7c1c902cda862bfdd833337d8f3917345307096b41a978a0d6bb",
    "scripts/wide.py":"71a94166a50b99affc44251abbf096d2ab7acde33a2fda35f1de02199e870c99",
    "independent/referee.py":"71ab05f6d1516b563ff7bd77dd271378edab59dc2b98cc825e8262cb872d9570"}
INTERVALS="75176f06695fa5306a745a9fc7e218f0000aa4d8e36ec15b791e2c3c8c66d18e"
TICKS='fdb3067c081e90cdafc37298b04ac5ca8a82c68f4866aa69e6079a3567faf0d5'
TMAX=1<<85
A=1<<149
M=(1<<144)+1
Z=(4,-3,2,1,-4,-2,-3,4)*8
U=tuple(k for a,b in zip(Z[::2],Z[1::2]) for k in (-b,a))
Z2=sum(x*x for x in Z)
def need(x,msg):
    if not x:raise ArithmeticError(msg)
def js(x):return json.dumps(x,separators=(',',':'),sort_keys=True).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def signed(w):return w if w>=0 else 32768-w
def config(p):
    p.add_argument('--base',type=Path,default=ROOT/'desktop/base')
    p.add_argument('--intervals',type=Path,default=ROOT/'centered_proof/result_v2/intervals.json')
    p.add_argument('--rows',type=Path,help='Optional new .gz file for the canonical JSONL records')
def read(base,table):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__,'use -IBS')
    for k,v in PINS.items():
        x=base/k
        need(not x.is_symlink() and sha(x.read_bytes())==v,('reader pin',k))
    need(not table.is_symlink() and sha(table.read_bytes())==INTERVALS,'table pin')
    # Pre-load the pinned dependencies in order. This requires no extra packages.
    for name in ('scripts/desktop','scripts/limbs','scripts/geometry','scripts/wide','scripts/series',
                 'post/centered','scripts/stream','independent/referee'):
        leaf=name.split('/')[-1]
        need(leaf not in sys.modules,'preloaded '+leaf)
        obj=importlib.util.spec_from_file_location(leaf,base/(name+'.py'))
        module=sys.modules[leaf]=importlib.util.module_from_spec(obj)
        obj.loader.exec_module(module)
    import centered,stream,referee
    img=(base/'scripts/series.bin').read_bytes()
    need(centered.provision()==img,'ROM')
    return centered,stream,referee,img,json.loads(table.read_bytes())
def route(t):
    n=abs(t)
    g=gcd(A,n)
    a=n//g
    if not 0<n<=TMAX or 6*a>=1<<41:return None
    k=(A//g).bit_length()-1
    return a,k
def order(a):
    b=(6*a).bit_length()
    return b,min(168,2*(820//b))
def schedule(reader,intervals):
    need(len(intervals)==2454 and intervals==sorted(intervals) and len({a for a,k in intervals})==2454,'families')
    slots={}; histogram=Counter(); digest=hashlib.sha256()
    need(len(reader.ORDERS)==42 and reader.ORDERS[:3]==bytes(3),'order length')
    for b in range(3,42):
        need(reader.ORDERS[b]==min(168,2*(820//b)),'off-grid orders')
    for a,start in intervals:
        need(type(a)==type(start)==int and a>0 and a%2==1 and 64<=start<=149,'odd family')
        for k in range(start,150):
            t=a<<(149-k)
            need(t not in slots and 1<=t<=TMAX,'tick collision')
            b,m=order(a)
            slots[t]=(a,k,b,m)
    positive=sorted(slots)
    need(len(positive)==29855 and max(positive)==TMAX and sorted(t for t in positive if t<=4177)==list(range(1,4177)),'frontier')
    need(sha(b''.join(t.to_bytes(19,'big')for t in positive))==TICKS,'tick digest')
    signed_ticks=[-t for t in reversed(positive)]+[0]+positive
    for t in signed_ticks:
        expected=route(t)
        need(reader.route(t)==expected,('route',t))
        if t:
            a,k,b,m=slots[abs(t)]
            need(expected==(a,k) and reader.ORDERS[b]==m and b*m<=1640,'order mismatch')
            histogram[str(m)]+=1
            digest.update(js([t,a,k,b,m])+b'\n')
        else:
            need(expected is None,'zero route')
            histogram['wide']+=1;digest.update(js([t,None])+b'\n')
    evidence=dict(signed=len(signed_ticks),through=4176,maximum=TMAX,first_absent=4177,positive_sha256=TICKS,
                  order_counts=histogram,signed_schedule_sha256=digest.hexdigest(),intervals_sha256=INTERVALS)
    return slots,signed_ticks,evidence
def compress(j,d,v,exponent):
    """Represent an integer vector sum by a partition of d token positions."""
    quot=[];rem=[]
    for x in v:
        a,b=divmod(x,d);quot.append(a);rem.append(b)
    cuts=sorted({0,d,*rem})
    for x,y in zip(cuts,cuts[1:]):
        row=[a+int(x<r) for a,r in zip(quot,rem)]
        need(max(map(abs,row))<128,'expected subnormals')
        yield [exponent,j,list(map(signed,row)),y-x]
def trio(delta):
    need(delta in (-1,0,1),'delta')
    data=[]
    for exponent,k in ((0,9),(-144,9+delta)):
        for j in range(7):
            p=comb(6,j)
            q=p*(-1)**j
            ell=0 if j%2 else (-1)**(3-j//2)*comb(3,j//2)
            d=396*p+11*k*q
            v=[(360*p+10*(2+k)*q)*z+40*ell*u for z,u in zip(Z,U)]
            data.extend(compress(j,d,v,exponent))
    need(sum(row[3] for row in data)==50688,'physical count')
    return data
def bank(rows,stream,ref):
    b=stream.build(rows)
    stream.check_bank(b)
    need(b==ref.make_bank(rows)==stream.build(list(reversed(rows))),'bank accumulation')
    return b
def expected(delta):return tuple(4400*M*delta*Z2*comb(12,j)*(-1)**j for j in range(13))
def checked_trio(stream,ref):
    need(Z2==sum(x*x for x in U) and sum(z*u for z,u in zip(Z,U))==0,'orthogonal basis')
    result={}
    for delta in (-1,0,1):
        rows=trio(delta)
        b=bank(rows,stream,ref)
        d,*n=zip(*b)
        need(ref.residual_margin(n,d,Z)==expected(delta),'twelfth-degree identity')
        for j,(x,*y) in enumerate(b):
            p=comb(6,j)
            q=p*(-1)**j
            ell=0 if j%2 else (-1)**(3-j//2)*comb(3,j//2)
            need(x==396*M*p+11*(9*M+delta)*q,'mass')
            need(y==[(360*M*p+10*(11*M+delta)*q)*z+40*M*ell*u for z,u in zip(Z,U)],'numerator')
        result[delta]=(b,sha(js(rows)),sha(js(b)))
    return result
class Log:
    def __init__(self,path):
        self.hash=hashlib.sha256();self.rows=0
        self.file=None if path is None else gzip.GzipFile(filename='',mode='wb',mtime=0,fileobj=path.open('xb'),compresslevel=6)
    def add(self,row):
        data=js(row)+b'\n'
        self.hash.update(data);self.rows+=1
        if self.file:self.file.write(data)
    def close(self):
        if self.file:
            f=self.file.fileobj
            self.file.close();f.close()
        return dict(count=self.rows,uncompressed_sha256=self.hash.hexdigest())
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__);config(p);o=p.parse_args()
    reader,stream,ref,image,tab=read(o.base,o.intervals)
    _,ticks,coverage=schedule(reader,tab)
    cases=checked_trio(stream,ref)
    plan=[(t,(-1,0,1)[i%3]) for i,t in enumerate(ticks)]
    words=tuple(map(signed,Z))
    votes=Counter();counts=Counter();rules=Counter();proof_digest=hashlib.sha256()
    ledger=Log(o.rows)
    for t,delta in plan:
        b=cases[delta][0]
        w,code,sig,near,lo,hi,f,bits,rule,pen,proof=reader.decide(b,t,image)
        sign=delta if t else 0
        status='YES' if sign>=0 else 'NO'
        need(w==words and code==status and near and f==expected(delta),('decision',t,delta))
        need(lo<=hi and bits==400,'interval')
        if t:
            need(proof[:2]==route(t) and proof[-1]==sign,('centered series',t,delta))
        else:need(proof is None,'zero route')
        proof_digest.update(js([t,delta,w,code,sig,near,lo,hi,f,bits,rule,pen,proof])+b'\n')
        votes[code]+=1;counts[str(sign)]+=1;rules[rule]+=1
        ledger.add([t,delta,code,sig,rule,int(near),None if proof is None else proof[-1]])
    print(json.dumps(dict(status='PASS',schedule=coverage,records=ledger.close(),decision_sha256=proof_digest.hexdigest(),
             schema=['T','delta','decision','interval','rule','nearest','series_vote'],
             labels=votes,signs=counts,exact_equalities=counts['0'],decisive_rules=rules,
             passed_words=votes['YES']*64,all_proposed_words=len(plan)*64,word_hex=''.join('%04x'%w for w in words),
             bank_sources={str(k):dict(rows_sha256=v[1],bank_sha256=v[2])for k,v in cases.items()},
             claims='Physical sweep with one matched synthetic bank per signed tick and a direct algebraic oracle.',
             parent_inputs=PINS),indent=2,sort_keys=True))
if __name__=='__main__':main()
