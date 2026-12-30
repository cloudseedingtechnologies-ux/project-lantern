"""Contact-aware sealing of the Factor498 packet. No metadata changes."""
import relay
from dataclasses import dataclass

def _contact(x):
    m=abs(x)
    t=(m+(1<<100))>>101
    if not 0<t<1<<134 or abs(m-(t<<101))>1:
        return 0
    b=max(0,t.bit_length()-9)
    return t if t&((2<<b)-1)==1<<b else 0

def _same(rows,lane,t,sign):
    return all((sign*v[lane+1]<<127)==t*v[0] for v in rows if v[0])

def _upper(g,step,sign):
    c=step>>328
    d=step&relay._HALF
    a=1<<328
    b=0
    plus=[0]*5
    minus=[0]*5
    for i in range(257):
        if i:
            w=a*c+((a*d+b*c+((b*d)>>328))>>328)
            a=w>>328
            b=w&relay._HALF
        v=g[i if sign>0 else 256-i]
        if v[0]:
            for j,r in enumerate(v):
                plus[j]+=a*r
                minus[j]+=b*r
    return tuple((u<<328)+w for u,w in zip(plus,minus))

def _fields(g,d,nums,step,orient,mode,counts):
    upper=None
    fields=[]
    for lane,n in enumerate(nums):
        x=(n<<228)//d
        t=_contact(x)
        if t:
            counts[0]+=1
            sg=-1 if n<0 else 1
            delta=(abs(n)<<127)-t*d
            if mode=='low' or abs(delta)>d>>109:
                side=(delta>0)-(delta<0)
                counts[1]+=1
            elif delta==0 and _same(g,lane,t,sg):
                side=0
                counts[2]+=1
            else:
                if upper is None:
                    upper=_upper(g,step,orient)
                    counts[3]+=1
                den=upper[0]
                gap=(abs(upper[lane+1])<<127)-(((t*(den>>328))<<328)+t*(den&relay._HALF))
                if abs(gap)<=den>>512:
                    counts[5]+=1
                    fields.append(x)
                    continue
                side=1 if gap>0 else -1
                counts[4]+=1
            y=sg*((t<<101)+side)
            counts[6]+=int(y!=x)
            x=y
        fields.append(x)
    return fields

def build(raw,mode='full'):
    if mode not in ('low','full'):
        raise ValueError('unknown mode')
    g=relay._group(raw)
    counts=[0]*7
    mask=sum(1<<i for i in range(4) if not any(row[i+1] for row in g))
    result=bytearray(15872)
    if mask==15:
        for j in range(0,8192,256):
            result[j]=15
        return bytes(result),tuple(counts)
    pairs=list(relay._pair(g))
    base=tuple(x<<251 for x in g[128])
    for m,inc in enumerate(relay.compact.steps(),1):
        v=relay.compact.row(m,inc)
        values=relay._both(v,pairs,base)
        del v
        for sign,(d,num) in zip((-1,1),values):
            peak=max(map(abs,num))
            marked=d<=(peak<<128) and (peak<<126)<(d<<4)
            if marked:
                centers=relay._precise(g,inc,sign)
            else:
                centers=_fields(g,d,num,inc,sign,mode,counts)
            off=(m-1)*512+256*(sign>0)
            result[off]=mask
            result[off+1]=marked
            for i,x in enumerate(centers):
                j=off+2+63*i
                result[j:j+63]=x.to_bytes(63,'little',signed=True)
    return bytes(result),tuple(counts)

@dataclass(frozen=True,init=False)
class SideReceiver(relay.Receiver):
    """Reconstruct from physical rows. For the same contract as Receiver."""
    def __init__(self,raw,archived_packet=None):
        packet,_=build(raw)
        if archived_packet is not None and (type(archived_packet)is not bytes or archived_packet!=packet):
            raise ValueError('archive and original input disagree')
        object.__setattr__(self,'packet',packet)
