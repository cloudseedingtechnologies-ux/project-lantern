"""Separate prospective coding lemma for remaining bytes. This is not Reserve."""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import sys,json,lzma,struct
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import proof_cases as pc
from raw_cases import vals
from optional import PINS
from proof_cases import check_real,hold,rom,slim,serialize,ref,sha


def lattice(x,y,r):
    # x is the prior Q480 result floored at F330. y is the Q560 ratio
    # in least BF16 units before the last floor.
    B=1<<(8*r)
    f=331+8*r
    A=(y*(1<<(f+1))//1)-(x<<(2+8*r))+B+1
    code=A//6
    hold(0<=code<B,'representable')
    c=int.from_bytes(code.to_bytes(r,'little'),'little')
    h=(x<<(1+8*r))-(B>>1)+1+3*c
    hold(-3<=2*(y*(1<<f)-h)<3,'centered bin')
    return h,c


def tests():
    S=1<<560
    # Bound for the old Q480 means, then a uniform covariance bound in
    # the new branch. The second check includes f=411.
    err=F(511<<132,S-511)
    hold(F(33,256)+(1<<330)*err<F(1,6),'pre-floor discrepancy')
    hold((1<<411)*err<F(1,2),'room')
    n=0
    for r in range(1,11):
        B=1<<(8*r)
        for x in (-(17<<330),-1,0,1,17<<330):
            for j in (-1,0,1,6,7):
                y=(x+F(j,6))/(1<<330)
                lattice(x,y,r)
                n+=1
            for code in (0,1,B//2,B-2,B-1):
                h=(x<<(1+8*r))-(B>>1)+1+3*code
                for u in (-3,-2,-1,0,1,2):
                    y=F(2*h+u,1<<(332+8*r))
                    hold(lattice(x,y,r)==(h,code),'exact bin')
                    n+=1
    return n


def inputs(paths):
    if not paths:
        yield from pc.streams()
        return
    for path,(name,pin) in zip(paths,PINS,strict=True):
        blob=Path(path).read_bytes()
        hold(sha(blob)==pin,'pin')
        data=lzma.decompress(blob)
        hold(len(data)==40960,'size')
        for i in range(2):
            yield name+str(i),data[i*20480:(i+1)*20480]


def main(paths):
    n=tests()
    counts=Counter()
    rows=[]
    for name,data in inputs(paths):
        _,p=slim(data)
        z=serialize(data,p,'Reserve')
        if z==p:continue
        a=ref._s.layout(data,p,rom('Extra338'))
        b=ref.layout(data,z,rom('Reserve'),'Reserve')
        keys,*columns=zip(*struct.iter_unpack('<5h',data),strict=True)
        for q,seq in b.items():
            if len(seq)==len(a[q]):continue
            truth=check_real.target(data,q)
            base,scale,_,mask=a[q][-1]
            r=(seq[-1][1]-328)//8
            hold(scale==330 and 1<=r<=10,'width')
            ys=vals(keys,columns,q)
            f=331+8*r
            digits=[]
            c=[0]*4
            for i,(x,y) in enumerate(zip(base,ys,strict=True)):
                if mask>>i&1:
                    hold(y==x==0,'mask')
                    continue
                c[i],byte=lattice(x,y,r)
                digits.append(byte)
                counts['fields']+=1
            w1,v1=pc.check_box(seq[-1],truth)
            w2,v2=pc.check_box((tuple(c),f,2,mask),truth)
            counts.update(boxes=1,coordinate_checks=4,changed_votes=int(v1!=v2),changed_words=int(w1!=w2))
            counts[v2]+=1
            rows.append([name,q,r,f,mask,digits,w2,v2])
    return dict(boundary_tests=n,counts=counts,observations=rows,verified=True)


if __name__=='__main__':print(json.dumps(main(sys.argv[1:]),sort_keys=True,separators=(',',':')))
