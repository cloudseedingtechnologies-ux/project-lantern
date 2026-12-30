"""Independent 48-bit decision reader. Network-free, integer operations only."""
from hashlib import sha256
from pathlib import Path

R=Path(__file__).resolve().parent
WIDTHS=(1,2,4,8,16,32)
KEYS=('true','flags','cert','cs1','cs2','cs3','bnb','lml')
class Invalid(Exception):
    pass
def check(p,why):
    if not p:raise Invalid(why)

def digest(b):return sha256(b).digest()

def row(bits):
    """Parse a 48-character string of 0s and 1s into the eight named fields."""
    check(len(bits)==48,'row length')
    edges=(0,7,12,13,20,27,34,41,48)
    fields=[int(bits[u:v],2)for u,v in zip(edges,edges[1:])]
    fields[2]=bool(fields[2])
    return tuple(fields)

def bits(data):return ''.join(format(c,'08b')for c in data)

def fields(plain):
    check(len(plain)>0 and not len(plain)%6,'unaligned record source')
    return [row(bits(plain[i:i+6]))for i in range(0,len(plain),6)]

def fee(x):
    """Patch byte count for one record."""
    a=x[3:]
    if a.count(a[0])<5:return 6
    return 2*int(a[0]!=x[0])

def predict(rows):
    """Return the exact selected payload length and whether the block is dense."""
    n=len(rows)
    long=sum(1 for t in rows if fee(t)==6)
    short=sum(1 for t in rows if fee(t)==2)
    charge=(13*n+7)//8+2*short+6*long
    return min(6*n,charge),charge>=6*n

def decode(data,n):
    check(n in WIDTHS,'width')
    check((13*n+7)//8<=len(data)<=6*n,'body length')
    if len(data)==6*n:
        rows=fields(data)
    else:
        pad=(-13*n)%8
        k=(13*n+pad)//8
        s=bits(data[:k])
        check(s[:pad]=='0'*pad,'nonzero padding')
        rows=[]
        for j in range(pad,len(s),13):
            header=s[j:j+13]
            rows.append(row(header+header[:7]*5))
        last=-1
        while k<len(data):
            nbytes,i=divmod(data[k],128);k+=1
            check(last<i<n,'patch order')
            count=1+4*nbytes
            v=tuple(data[k:k+count]);k+=count
            check(len(v)==count and max(v)<128,'patch data')
            rows[i]=rows[i][:3]+(v if nbytes else v*5)
            check(fee(rows[i])==count+1,'nonminimal exception')
            last=i
    check(predict(rows)[0]==len(data),'canonical storage')
    return rows
