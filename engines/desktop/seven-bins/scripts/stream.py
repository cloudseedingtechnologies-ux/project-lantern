"""Physical synthetic seven-bin rows to a validated un-oriented bank. Pure stdlib."""
A, U = 1<<149, 1<<133
def require(b, what):
    if not b:
        raise ValueError(what)

def decode(w):
    require(type(w) is int and 0<=w<65536 and w&0x7fff<=0x3f80, "BF16 value")
    u=w&32767
    k=u>>7
    val=u if k==0 else (128 | (u&127))<<(k-1)
    return -val if w>>15 else val

def build(rows):
    b=[[0]*65 for _ in range(7)]
    count=0
    for a,j,v,c in rows:
        require(type(a) is type(j) is type(c) is int and -144<=a<=0 and 0<=j<=6 and
                len(v)==64 and 0<c<=65536-count, "record")
        count+=c
        d=c<<(144+a)
        dest=b[j]
        dest[0]+=d
        for k,w in enumerate(v,1):
            dest[k]+=decode(w)*d
    require(count,"empty stream")
    return tuple(map(tuple,b))

def check_bank(b):
    require(len(b)==7 and all(len(row)==65 and all(type(x) is int for x in row) and
        row[0]>=0 and all(abs(x)<=row[0]<<133 for x in row[1:]) for row in b) and
        1<=sum(row[0] for row in b)<=1<<160,"stored bank")
