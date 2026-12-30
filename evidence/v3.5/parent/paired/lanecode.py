"""EE3.4 signed four-lane release. Adaptive frames are scanned in full."""
from cache32 import Q,SIZES,H,word,code,need,encode,decode
import word60 as W,uniform,struct

def zig(x):
    return 2*x if x>=0 else -2*x-1

def solve(v,mode):
    # Prefix DP. Cost per segment includes the entire 3-byte tag and any byte padding.
    dif=[0]+[min(15,zig(x-y).bit_length())for x,y in zip(v[1:],v)]
    memo=[(0,0,0,0)];trials=0
    for j in range(1,33):
        z=0;best=None
        for i in range(j-1,-1,-1):
            if mode=='any' or (j-i in SIZES and j%(j-i)==0):
                trials+=1
                cand=(memo[i][0]+3+((j-i-1)*z+7)//8,memo[i][1]+1,i,z)
                if best is None or cand<best:best=cand
            z=max(z,dif[i])
            if mode=='dyad' and (j-i)==(j&-j):break
        memo.append(best)
    plan=[]
    j=32
    while j:
        _,_,i,k=memo[j]
        plan.append((i,j,k));j=i
    return memo[-1][0],plan[::-1],trials

def emit(v,plan):
    out=bytearray()
    for i,j,k in plan:
        n=j-i
        out.extend((n-1+(k<<5)+(v[i]<<9)).to_bytes(3,'little'))
        a=0
        for t in range(i+1,j):
            r=v[t] if k==15 else zig(v[t]-v[t-1])
            need(0<=r<1<<k,'lane width')
            a|=r<<((t-i-1)*k)
        out.extend(a.to_bytes(((n-1)*k+7)//8,'little'))
    return bytes(out)

def lanes(rows,mode):
    out=[];trials=0
    for v in zip(*(t[1]for t in rows)):
        col=[code(x)for x in v]
        sz,plan,work=solve(col,mode)
        out.append((col,sz,plan));trials+=work
    return out,trials

def body(rows,w,plans):
    if w==0:return W.pack(rows)
    if w==255:return b''.join(emit(v,plan) for v,_,plan in plans)
    index=bytearray();data=bytearray()
    for i in range(0,32,w):
        d=encode(rows[i:i+w])[0]
        index+=struct.pack('<HB',44+96//w+len(data),len(d))
        data+=d
    return bytes(index+data)

def frame(uid,packet,method,rows,tier):
    need(len(rows)==32 and all(v in ('YES','IMPOSSIBLE')for v,w in rows),'domain')
    vals={0:316};work=0;plans=[]
    if tier!='flat':
        vals.update(uniform.lengths(dict(zip(Q,rows))))
        if tier!='uniform':
            plans,work=lanes(rows,tier)
            vals[255]=76+sum(l for _,l,_ in plans)
    w=min(vals,key=vals.get)
    no=sum((v=='IMPOSSIBLE')<<i for i,(v,t)in enumerate(rows))
    # 32 bytes identify raw + setup + query contract + augmented packet.
    tag=H(b'EE34-SCALAR'+method.encode()+uid+packet)
    x=b'E34'+bytes([w])+bytes([1,0,0,0])+tag+struct.pack('<I',no)+body(rows,w,plans)
    need(len(x)+32==vals[w],'size prediction')
    count=sum(len(p)for _,_,p in plans) if w==255 else 32//w if w else 1
    return x,H(x),dict(width=w,size=len(x)+32,segments=count,costs=vals,dp=work)

def parse(tag,x,pin):
    need(H(x)==pin and x[:3]==b'E34' and x[4:8]==bytes([1,0,0,0]) and x[8:40]==tag,'binding')
    no=int.from_bytes(x[40:44],'little');w=x[3]
    if not w:r=W.unpack(x[44:])
    elif w==255:
        p=44;cols=[]
        for _ in range(4):
            col=[]
            while len(col)<32:
                need(p+3<=len(x),'short header')
                t=int.from_bytes(x[p:p+3],'little');p+=3
                n=1+(t&31);k=(t>>5)&15;v=t>>9
                b=((n-1)*k+7)//8
                need(len(col)+n<=32 and p+b<=len(x),'bounds')
                u=int.from_bytes(x[p:p+b],'little');p+=b
                col.append(word(v))
                for j in range(n-1):
                    a=u&((1<<k)-1);u>>=k
                    v=a if k==15 else v+((a>>1)^-(a&1))
                    need(0<=v<32768,'word')
                    col.append(word(v))
                need(not u,'padding')
            cols.append(col)
        need(p==len(x),'trailing')
        r=[('IMPOSSIBLE'if no>>i&1 else'YES',row)for i,row in enumerate(zip(*cols))]
    else:
        need(w in SIZES,'schema');p=44+96//w;r=[]
        for j in range(32//w):
            a,l=struct.unpack_from('<HB',x,44+3*j)
            need(a==p and l and a+l<=len(x),'directory')
            r.extend(decode(x[a:a+l],w));p+=l
        need(p==len(x),'tail')
    need(len(r)==32 and sum((v=='IMPOSSIBLE')<<i for i,(v,t)in enumerate(r))==no,'status')
    for label,words in r:W._slot(label,words)
    return r

