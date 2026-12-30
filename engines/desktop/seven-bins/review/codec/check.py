"""Independent envelope count, canonical header and tests for the supplied offline codec."""
from pathlib import Path
from hashlib import sha256
from math import comb, factorial
import random
import sys
import json

ROOT=Path(__file__).resolve().parents[2]
PIN={'engineering/composition.py':'057d4d23eebe4d154562dc0ffefa470e0f5ed28b197e8a75ab0a74b0035ffafc',
     'engineering/frame_test.py':'3cc889366037130da3e570138da5e1240ea8652b7dfb3dd305e33aae616c36d2',
     'theory/packed_bank.py':'a8dca45948e7a02e1db1760d84826c118bc12c7dfc98e785f793f74f4e354a4b'}
def need(c,t):
    if not c:raise ArithmeticError(t)
for s,h in PIN.items():need(sha256((ROOT/s).read_bytes()).hexdigest()==h,'source hash')
sys.path.insert(0,str(ROOT/'engineering'))
import composition as c

M=1<<144
U=1<<133
N=65536
SLOTS=455
L=60032
P=2072
SIZE=16445
BASE=1<<134
PER=factorial(64)
SEED=9404327

def envelope():
    # For each count integrate over n <= sum x <= nM-7, mapping D_j=floor(x_j)+1.
    # For n>=2 integrate the growing outer volume on [n-1,n]. Exclude n=1
    # from this integral, then overcharge the inner volume by N^456.
    bottom=factorial(456)*M
    top=256*(2*U)**448*factorial(64)**7*((N*M-7)**456-(M-7)**456-456*M*N**456)
    need(top>(bottom<<131552),'strict state lower bound')
    need(P==(PER**7-1).bit_length() and L==64*7*134,'fixed widths')
    return (top*1000000)//(bottom<<131552)

def rank_bits(count):
    return (comb(count*M+SLOTS,SLOTS)-1).bit_length()

def header(n):
    # Transmit these conceptual bits most significant first. Payload is unchanged.
    if n>=65517:return 7,N-n
    h=min(20,8+(65516-n)//100)
    start=240*(1<<(h-8))-200
    return h,start+65516-100*(h-8)-n

def headers():
    occupied=0
    classes={}
    for n in range(N,-1,-1):
        h,code=header(n)
        need(0<=code<1<<h,'prefix code')
        start=code<<(20-h)
        need(start==occupied,'overlap or gap')
        occupied+=1<<(20-h)
        if h not in classes:
            classes[h]=dict(max_count=n,max_bits=h+8+L+P+rank_bits(n))
            need(classes[h]['max_bits']==131553,'header bound')
    need(occupied==1047157<=1<<20 and len(classes)==14,'coverage')
    baseline=[25+L+P+rank_bits(64512),19+L+P+rank_bits(N)]
    need(baseline==[131552,131557] and max(baseline)<=8*SIZE,'reader bounds')
    return dict(count_codes=N+1,leaves_occupied=occupied,max_bits_by_class=classes,
                original_max_bits=baseline)

def cases():
    absent=(0,)*65
    yield 'empty',(0,0,(absent,)*7)
    yield 'last status',(0,255,(absent,)*7)
    yield 'low count',(1,1,((1,*([U,-U,0,1]*16)),)+(absent,)*6)
    for n in [64512,64513,N]:
        d=n*M
        yield 'highest rank '+str(n),(n,255,((d,*([d*U]*64)),)+(absent,)*6)
    # Descending high digits attain the last possible rank for every permutation.
    yield 'last permutation',(448,27,((64,*(i*BASE-64*U for i in range(64,0,-1))),)*7)
    # All ties on the high digits, low digits in reverse order.
    yield 'stable ties',(7,17,((1,*(U-i for i in range(1,65))),)*7)
    rng=random.Random(SEED)
    rows=[]
    for j in range(7):
        d=(9362+(j<=1))*M
        rows.append((d,-d*U,d*U,*(rng.randint(-d*U,d*U) for _ in range(62))))
    yield 'dense envelope',(N,219,tuple(rows))

def direct(state):
    # Direct certificate of each field, avoiding the codec's product and inverse.
    n,status,rows=state
    num=0
    upper=[]
    for d,*vals in rows:
        tmp=[]
        for v in vals:
            a,b=divmod(v+U*d,BASE)
            tmp.append(a)
            upper.append(b)
        order=sorted(range(64),key=lambda i:(tmp[i],i))
        e=sum(factorial(63-p)*sum(w<idx for w in order[p+1:]) for p,idx in enumerate(order))
        num=num*PER+e
    # Stars are masses, bars are high digits and final denominators. Rank in colex order.
    stars=bars=r=0
    for d,*vals in rows:
        digits=sorted((v+U*d)//BASE for v in vals)
        for h in digits+[d]:
            r+=comb(stars+h+bars,bars+1)
            bars+=1
        stars+=d
    need(bars==455 and r<comb(n*M+455,455),'direct rank')
    if n>64512:head,width=1+2*status+512*(n-64513),19
    else:head,width=2*status+512*n,25
    payload=r*(1<<P)+num
    for low in reversed(upper):payload=payload*BASE+low
    need(payload.bit_length()+8+header(n)[0]<=131553,'alternate header')
    return ((payload<<width)+head).to_bytes(SIZE,'little'),r,num

def digits():
    # Check exact bracket endpoints against independent binomials at every k.
    # w = k! times a legal rank. The lower endpoint for a=k-1 is zero.
    tests=0
    for k in range(1,456):
        limit=k+2+(k%31)
        for a in [k-1,k,limit-1]:
            v=comb(a,k)
            for w in [v,comb(a+1,k)-1]:
                got=c.choose_digit(w*factorial(k),k,limit)
                need(got==(a,v*factorial(k)),'small binomial digit')
                tests+=1
    for k in [2,3,17,127,454,455]:
        a=(1<<160)+k-1
        for w in [comb(a,k),comb(a+1,k)-1]:
            got=c.choose_digit(w*factorial(k),k,a+1)
            need(got==(a,comb(a,k)*factorial(k)),'maximum digit')
            tests+=1
    return tests

def damaged():
    # Upper zeros, out-of-range digits and invalid orderings are rejected.
    bad=dict(short=bytes(SIZE-1),long=bytes(SIZE+1))
    for label,v in [
        ('low header overflow',64513<<9),('count lower mass',1<<9),
        ('invalid numerator',1<<25),('permutation overflow',PER**7<<(25+L)),
        ('bad tie order',1<<(25+L)),('nonzero rank at count zero',1<<(25+L+P)),
        ('top bit',1<<(8*SIZE-1)),('all ones',(1<<(8*SIZE))-1)]:
        bad[label]=v.to_bytes(SIZE,'little')
    out={}
    for label,blob in bad.items():
        try:c.unpack(blob)
        except ValueError as e:out[label]=str(e)
        else:raise ArithmeticError('bad frame accepted '+label)
    # A different, valid status can survive a byte alteration. External integrity is needed.
    one=bytes([2])+bytes(SIZE-1)
    need(c.unpack(one)[:2]==(0,1) and c.pack(c.unpack(one))==one,'valid mutation')
    return out

def audit():
    digest=sha256()
    seen={}
    for name,state in cases():
        blob=c.pack(state)
        expected,r,num=direct(state)
        need(blob==expected and c.unpack(blob)==state,'audit '+name)
        if name.startswith('highest'):
            need(r==comb(state[0]*M+455,455)-1,'extreme rank')
        if name=='last permutation':need(num==PER**7-1,'extreme permutation')
        digest.update(blob)
        seen[name]=int.from_bytes(blob,'little').bit_length()
    return dict(source_sha256=PIN,lower_ratio_vs_16444B_floor_millionths=envelope(),
        header=headers(),example_bits=seen,sha256=digest.hexdigest(),seed=SEED,
        malformed=damaged(),valid_bit_flip='different valid status',digit_checks=digits())

if __name__=='__main__':
    print(json.dumps(audit(),indent=2,sort_keys=True))
