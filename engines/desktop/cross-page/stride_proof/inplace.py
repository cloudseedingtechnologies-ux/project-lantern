"""Finite packed split schedule, outside the reader. One 28,672-byte work array."""
N = 2048
W = 14
MAX = 1<<18
MASK = (1<<20)-1


def guard(ok,msg):
    if not ok:
        raise ArithmeticError(msg)


def encode(x,y,v,length=1):
    guard(-128<=x<=128 and -128<=y<=128 and 1<=length<=256,"point/length")
    t=x+128+((y+128)<<9)+((length-1)<<18)
    for j,a in enumerate(v):
        guard(-MAX<=a<=MAX,"volume")
        t|=(a&MASK)<<(26+20*j)
    return t.to_bytes(W,"little")


def point(data,i):
    t=int.from_bytes(data[W*i:W*(i+1)],"little")
    return (t&511)-128,((t>>9)&511)-128


def record(data,i):
    t=int.from_bytes(data[W*i:W*(i+1)],"little")
    vec=tuple((((t>>(26+20*j))&MASK)^(1<<19))-(1<<19) for j in range(4))
    return (t&511)-128,((t>>9)&511)-128,vec,1+((t>>18)&255)


def store(data,i,encoded):
    guard(0<=i<N and len(encoded)==W,"buffer overwrite")
    data[W*i:W*(i+1)]=encoded


def heapsort(data,n,u,v):
    # Constant auxiliary records. The second key distinguishes nonprimitive
    # residue classes; the final scalar increases by a fixed step on each.
    def key(i):
        a,b=point(data,i)
        return u*b-v*a, a%u if u else b%v, a if u else b
    def swap(i,j):
        tmp=data[W*i:W*(i+1)]
        store(data,i,data[W*j:W*(j+1)])
        store(data,j,tmp)
    def sift(i,last):
        while 2*i+1<last:
            j=2*i+1
            if j+1<last and key(j+1)>key(j):
                j+=1
            if key(i)>=key(j):
                break
            swap(i,j)
            i=j
    for i in reversed(range(n//2)):
        sift(i,n)
    for j in reversed(range(1,n)):
        swap(0,j)
        sift(0,j)


def packed_divide(data,n,u,v):
    guard(len(data)==W*N and 0<n<=N and (u>0 or u==0 and v>0),"input")
    heapsort(data,n,u,v)
    max_run=0
    # Pass 1 checks size and divisibility, leaving sorted input intact.
    # Pass 2 commits run descriptors into the consumed prefix.
    for write in (False,True):
        runs=count=0
        z=(0,0,0,0)
        volume=[0]*4
        for i in range(n):
            x,y,vec,_=record(data,i)
            if any(z):
                length=(x-prevx)//u if u else (y-prevy)//v
                if length<=0 or (prevx+length*u,prevy+length*v)!=(x,y):
                    return None
                count+=length
                if count>N:
                    return None
                for j,c in enumerate(z):
                    volume[j]+=length*abs(c)
                    if volume[j]>MAX:
                        return None
                if write:
                    guard(runs<i,"would overwrite unread input")
                    store(data,runs,encode(prevx,prevy,z,length))
                    max_run=max(max_run,length)
                runs+=1
            z=tuple(a+b for a,b in zip(z,vec))
            prevx,prevy=x,y
        if any(z):
            return None
    # Every descriptor expands to at least one record. Filling from the end
    # cannot overwrite an unread descriptor.
    cursor=count
    for i in reversed(range(runs)):
        x,y,z,length=record(data,i)
        cursor-=length
        guard(cursor>=i,"would overwrite unread descriptor")
        for step in range(length):
            store(data,cursor+step,encode(x+step*u,y+step*v,z))
    guard(cursor==0,"length")
    return count,runs,max_run


def trial(P,u,v):
    # Packing, snapshots and the returned Python dict are control-only work.
    data=bytearray(W*N)
    for i,((x,y),val) in enumerate(P.items()):
        store(data,i,encode(x,y,val))
    ret=packed_divide(data,len(P),u,v)
    result={}
    for i in range(len(P) if ret is None else ret[0]):
        x,y,vec,span=record(data,i)
        guard(span==1 and (x,y) not in result,"record")
        result[x,y]=vec
    if ret is None:
        guard(result==P,"rejected division modified coefficients")
        return None
    return result,ret
