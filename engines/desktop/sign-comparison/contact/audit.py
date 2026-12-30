"""Offline: every nearest-word test and the actual accuracy sign, from raw rows.
Needs the two pre-checked archives as described in README. No production implementation,
high-precision reference, generator, model or private secrets imported. CPU only.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
from itertools import zip_longest
import sys,os,lzma,json,re
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import algebra,rational,reduced
from algebra import need
PACK='466eab64bca3c9c5a9f6a4f4ebce4b9fa84624cb39cd32959f8a78b81e63147c'
PHYSICAL='be36192bf85d812a903897682edecfa199d6970a31e09b045ff23ccad6c2570d'
RAW={
 'fourth':('series','508dfde398594d5bc56a0b90a8f749ce89244c9a727a150e31d0a5a6f31fd0b6',
    '08b9c19c5148b8948c5ec25ddf5f8bf5dec493f7299f5debdbb327d0ddc6f2d1'),
 'fifth':('centered','942776e5658178dd45478b72b423b2ed519ef6812aa9e91170875a910e49a2b9',
    '0debaacb80b1da41c57d7ca4d726d40051bf05bff58386f7cd0507fb2c0e2206')}
def js(x):return json.dumps(x,separators=(',',':'),sort_keys=True).encode('ascii')
def digest(x):return sha256(x).hexdigest()
def tables():
    buf=(HERE/'map.bin').read_bytes()
    need(digest(buf)==PACK and buf==algebra.encode(),'table bytes')
    out={h:algebra.unpack(buf,h) for h in (3,4)}
    need(all(z==algebra.matrix(12,h) for h,z in out.items()),'map values')
    return out
def scan(root,panel,what,pin):
    state=sha256()
    with lzma.open(root/'evidence'/panel/(what+'.jsonl.xz')) as f:
        for raw in f:
            state.update(raw)
            yield json.loads(raw)
    need(state.hexdigest()==pin,'source '+panel+' '+what)
def paired(root,panel):
    if panel in RAW:
        method,p1,p2=RAW[panel]
        # Exhaust both generators at the end, including both SHA-256 checks.
        for a,b in zip_longest(scan(root,panel,'inputs',p1),scan(root,panel,'raw',p2)):
            need(a and b and a[0]==b[0],'mispaired')
            key,group,index,t,rows,_=a
            rec=b[1][method]
            yield key,group,t,rows,rec[0],rec[1]
    else:
        path=HERE.parent/'records/physical.jsonl.xz'
        need(digest(path.read_bytes())==PHYSICAL,'physical pin')
        with lzma.open(path) as f:
            for _,_,_,t,rows,_,record in map(json.loads,f):
                neg=panel=='reflections'
                k,t,code=record[int(neg)][:3]
                if neg:rows=[[a,6-j,w,d] for a,j,w,d in rows]
                yield k,panel,t,rows,code,'YES'
def units(idx):
    n=abs(idx)
    z=n if n<128 else (128+(n%128))<<(n//128-1)
    return -z if idx<0 else z
def word(w):
    need(type(w) is int and 0<=w<=65535 and (w&32767)<=0x3f80,'word')
    return 32768-w if w&32768 else w
VAL={w:units(word(w)) for low in range(0x3f81) for w in (low,32768+low)}

def unpack(T,rows,code):
    need(type(T) is int and abs(T)<=1<<149 and type(rows) is list,'input')
    need(isinstance(code,str) and re.fullmatch('[0-9a-f]{256}',code),'proposal length')
    words=[int(code[k:k+4],16) for k in range(0,256,4)]
    need(32768 not in words,'signed zero proposal')
    indices=[word(w) for w in words]
    d=[0]*7;n=[[0]*7 for _ in range(64)];total=0
    for e,j,v,c in rows:
        need(type(e) is type(j) is type(c) is int and 0<=j<=6 and -144<=e<=0 and
             type(v) is list and len(v)==64 and 1<=c<=65536-total,'row')
        if T<0:j=6-j
        m=c<<(e+144);total+=c;d[j]+=m
        for k,u in enumerate(v):
            need(type(u) is int and u in VAL,'BF16 range')
            if u:n[k][j]+=VAL[u]*m
    need(0<total<=65536,'mass')
    return d,n,indices

def margin(d,n,indices):
    # Explicit coefficient products. No compressed Gram arithmetic.
    f=[0]*13
    for row,idx in zip(n,indices,strict=True):
        w=units(idx)
        err=[u-v*w for u,v in zip(row,d)]
        for i in range(7):
            for j in range(i+1):
                f[i+j]+=(row[i]*row[j]-100*err[i]*err[j])<<(i!=j)
    return f

def certify(f,T):
    # Preserve every stage that reaches the guard even when an alternate proof works.
    sig,way,bits=algebra.prove(f,T)
    if sig is not None:return sig,way,bits
    prefix=way+'/'
    sig=rational.interval(f,T)
    if sig is not None:return sig,prefix+'ratio',bits
    for h in (1,2,3,4):
        sig,way,b,_=reduced.reduced(f,T,h)
        bits=max(bits,b)
        if sig is not None:return sig,prefix+'reduced'+str(h),bits
        if way=='width':break
    return None,prefix+way,bits

def record(key,T,rows,code,table):
    need(digest(js([T,sorted(rows)]))==key,'physical id')
    d,n,indices=unpack(T,rows,code)
    t=abs(T)
    f=margin(d,n,indices)
    peak=0;ties=0;guard=True;decisions=[]
    for row,idx in zip(n,indices,strict=True):
        for side in (-1,1):
            mid=units(idx+side)+units(idx)
            coeff=[side*(mid*b-2*y) for b,y in zip(d,row)]
            s,how,bits=certify(coeff,t)
            decisions.append(how);peak=max(peak,bits)
            if s is None:guard=False
            else:
                need(s>0 or (not s and idx%2==0),'word or parity')
                ties+=s==0
    s,how,bits=certify(f,t)
    result='OPEN' if s is None else 'YES' if s>=0 else 'NO' if guard else 'OPEN'
    diag=None
    if t and any(f):
        h=3 if 149-((t&-t).bit_length()-1)>=115 else 4
        alt,reason,cap,z=algebra.lift(f,t,h,table=table[h])
        need(alt is None or s is None or alt==s,'single vote error')
        diag=[h,alt,reason,cap,digest(js(z))]
    return [key,digest(code.encode()),digest(js(f)),result,guard,ties,how,
        dict(Counter(decisions)),max(peak,bits),digest(js(decisions)),diag]

def paneltest(base,tag,table):
    log=[];total=Counter();adj=Counter();acc=Counter();names=defaultdict(Counter)
    fixed=defaultdict(Counter);seen=set()
    for key,group,T,rows,code,expected in paired(base,tag):
        need(key not in seen,'duplicate physical key')
        seen.add(key)
        rec=record(key,T,rows,code,table)
        _,_,_,answer,guard,ties,how,methods,peak,_,diag=rec
        need(answer in (expected,'OPEN'),'reported outcome differs')
        log.append(rec)
        total['words']+=64;total[answer]+=1;total['ties']+=ties
        total['nearest_vectors']+=guard;total['calls']+=1
        names[group][answer]+=1;adj.update(methods);acc[how]+=1
        if diag:
            h,s,status,cap,_=diag
            fixed[group][str(h)+'_'+str(s if s else status)]+=1
    n=768 if tag in RAW else 168
    need(n==len(log) and sum(adj.values())==128*n and sum(acc.values())==n,'coverage')
    return dict(totals=total,adjacent=adj,margin=acc,groups=names,one_height_diagnostic=fixed,
                maximum_guard_admitted_bits=max(r[8] for r in log),digest=digest(js(log)),records=log)
def main(root):
    table=tables()
    data={tag:paneltest(root,tag,table) for tag in ('fourth','fifth','edges','reflections')}
    status='PASS' if all((not p['totals'].get('OPEN')) and p['totals']['nearest_vectors']==p['totals']['calls']
           for p in data.values()) else 'INCOMPLETE'
    print(json.dumps(dict(status=status,scope='Offline proposal verification. Extra methods and variable work. Retrospective.',
          maps=PACK,physical=PHYSICAL,pins=RAW,panels=data),sort_keys=True,separators=(',',':')))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
