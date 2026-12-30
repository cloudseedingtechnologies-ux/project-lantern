"""Check exact physical rows and projection bounds, without the design search."""
import argparse
import hashlib
import json
from math import factorial, isqrt
from pathlib import Path
import struct
from functools import lru_cache
import os
HERE=Path(__file__).resolve().parent
def need(b,note):
    if not b:
        raise ValueError(note)
def digest(b):
    return hashlib.sha256(b).hexdigest()
def keys(raw):
    need(type(raw) is bytes and len(raw)==20480,'wire size')
    count=[0]*257
    signed=[[0]*4 for i in count]
    absolute=[[0]*4 for i in count]
    nonzero=[]
    for i,x,y,z,t in struct.iter_unpack('<5h',raw):
        row=(i,x,y,z,t)
        need(max(map(abs,row))<=128,'tick range')
        count[i+128]+=1
        if any(row[1:]):
            nonzero.append(row)
        for j,v in enumerate(row[1:]):
            signed[i+128][j]+=v
            absolute[i+128][j]+=abs(v)
    need(min(count)>0,'full support')
    return count,signed,absolute,nonzero

def material(spec):
    A=spec['first']
    B=spec['second']
    h=[min(u,v)for u,v in zip(A,B)]
    need(len(A)==len(B)==257 and sum(A)==sum(B)==2048 and min(h)>0,'counts')
    rows=[]
    for k,(*values,n) in enumerate(zip(*spec['lanes'],h,strict=True),-128):
        need(len(values)==4 and max(map(abs,values))<=128*n,'numerator field')
        fields=[]
        for v in values:
            a,b=divmod(abs(v),128)
            fields.append(([128]*a+([b] if b else [])+[0]*n)[:n])
        for j in range(n):
            row=[v[j] if values[i]>=0 else -v[j] for i,v in enumerate(fields)]
            rows.append(struct.pack('<5h',k,*row))
    common=b''.join(rows)
    return tuple(common+b''.join(struct.pack('<5h',i,0,0,0,0)*(c-n)
                          for i,(c,n)in enumerate(zip(counts,h),-128)) for counts in (A,B))

# All weights use the same positive scale. The Taylor sum through degree 192
# has integer numerator over 192! times 512^192. Multiply that denominator by
# 193 times 512. Then twice the first omitted numerator is exactly 2*i^193.
# Since i <= 256, the ratio of every following term to its predecessor is
# at most 1/388, and the widened upper endpoint encloses the entire remainder.
@lru_cache(maxsize=None)
def exp_bounds(i):
    need(0<=i<=256,'exponent')
    n=0
    for j in range(192,-1,-1):
        n=n*i+factorial(192)//factorial(j)*512**(192-j)
    lo=n*193*512
    return lo,lo+2*i**193

def add(v):
    lo=hi=0
    for i,x in enumerate(v):
        a,b=exp_bounds(i)
        lo+=x*(a if x>=0 else b)
        hi+=x*(b if x>=0 else a)
    return lo,hi
def square(a,b):
    return (0 if a<=0<=b else min(a*a,b*b)),max(a*a,b*b)

def bounds(physical):
    counts,sums,absolute,nonzero=physical
    dl,dh=add(counts)
    need(dh>=dl>0,'mass')
    numerators=[tuple(n<<126 for n in add(slot))for slot in zip(*sums)]
    truth_lo=truth_hi=error_lo=error_hi=0
    words=[]
    for j,(lo,hi)in enumerate(numerators):
        need(lo<=hi,'interval')
        if j==0:
            need(dh<2*lo and 2*hi<3*dl,'nearest BF16 one')
            words.append(1)
            a,b=square(lo-dh,hi-dl)
        else:
            need(-dl<2*lo<=2*hi<dl,'nearest BF16 zero')
            need(lo>0 or hi<0 or lo==hi==0,'signed zero')
            words.append(32768 if hi<0 else 0)
            a,b=square(lo,hi)
        error_lo+=a
        error_hi+=b
        a,b=square(lo,hi)
        truth_lo+=a
        truth_hi+=b
    lo,hi=truth_lo-100*error_hi,truth_hi-100*error_lo
    need(lo>0 or hi<0,'strict comparison')
    # lo_gap / (10*2^512) <= relative error - 1/10 <= hi_gap / (10*2^512)
    u=1<<512
    lo_gap=isqrt((100*error_lo*u*u)//truth_hi)-u
    hi_gap=isqrt((100*error_hi*u*u)//truth_lo)+1-u
    need((lo_gap>0 and hi<0) or (hi_gap<0 and lo>0),'directed square roots')
    return dict(decision='YES'if lo>0 else 'IMPOSSIBLE',nearest=words,
                signed_error_minus_tenth=[lo_gap,hi_gap],divisor=10*u)

def verify(A,B,d):
    a,b=keys(A),keys(B)
    need(a[1:]==b[1:],'nonzero rows or signed sums changed')
    need(a[0]!=b[0],'identical counts')
    diff=[y-x for x,y in zip(a[0],b[0])]
    m=[sum((k-128)**j*x for k,x in enumerate(diff))for j in range(d+1)]
    need(not any(m[:-1]) and m[-1]!=0,'moment order')
    rows=[bounds(x)for x in (a,b)]
    need(rows[0]['nearest']==rows[1]['nearest'],'different nearest')
    need(rows[0]['decision']=='YES'and rows[1]['decision']=='IMPOSSIBLE','missing flip')
    first=next(i for i,(x,y)in enumerate(zip(A,B)) if x!=y)//10
    return dict(q=1,matched_through=d-1,first_different=d,difference=m[-1],
                occupied=257,nonzero_rows=len(a[3]),common_rows=sum(map(min,zip(a[0],b[0]))),
                first_changed_row_index=first,count_difference_l1=sum(map(abs,diff)),
                raw_sha256=[digest(A),digest(B)],ordered=rows)
def main():
    os.umask(0o077)
    cli=argparse.ArgumentParser()
    cli.add_argument('--save',type=Path)
    args=cli.parse_args()
    if args.save:
        args.save.mkdir(mode=0o700)
    data=json.loads((HERE/'witnesses.json').read_bytes())
    results=[]
    for row in data:
        d=row['order']
        A,B=material(row)
        answer=verify(A,B,d)
        if args.save:
            for label,raw in [('A',A),('B',B)]:
                file=args.save/('order%d_%s.bin'%(d,label))
                with file.open('xb')as f:
                    f.write(raw)
                need(file.read_bytes()==raw,'reread')
        results.append(answer)
    print(json.dumps(dict(status='PASS',pairs=results),indent=2,sort_keys=True))
if __name__=='__main__':
    main()

