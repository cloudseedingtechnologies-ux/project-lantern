"""Optional signed-zero output convention. Reuses the original numerical test."""
from dataclasses import dataclass
import relay
import side

def _correct(g,inc,sign,d,num,xs,mask,counts):
    if max(map(abs,xs)) < 15<<102:
        return xs
    totals=None
    for j,x in enumerate(xs):
        if mask>>j&1 or abs(x)>1:
            continue
        counts[0]+=1
        v=num[j]
        if (abs(v)<<126) > d>>110:
            counts[1]+=1
        else:
            if totals is None:
                totals=side._upper(g,inc,sign)
                counts[2]+=1
            v=totals[j+1]
            if (abs(v)<<126) <= totals[0]>>513:
                counts[4]+=1
                continue
            counts[3]+=1
        xs[j]=1 if v>0 else -1
        counts[5]+=int(xs[j]!=x)
    return xs

def build(raw):
    g=relay._group(raw)
    stats=[0]*6
    counts=[0]*7
    mask=sum(1<<i for i in range(4) if not any(row[i+1] for row in g))
    result=bytearray(15872)
    if mask==15:
        for j in range(0,8192,256):
            result[j]=15
        return bytes(result),tuple(stats)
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
                fields=side._fields(g,d,num,inc,sign,'full',counts)
                centers=_correct(g,inc,sign,d,num,fields,mask,stats)
            off=(m-1)*512+256*(sign>0)
            result[off]=mask
            result[off+1]=marked
            for i,x in enumerate(centers):
                j=off+2+63*i
                result[j:j+63]=x.to_bytes(63,'little',signed=True)
    return bytes(result),tuple(stats)

@dataclass(frozen=True,init=False)
class SignedReceiver(relay.Receiver):
    """Return a negative zero for a zero word with a negative center."""
    def __init__(self,raw,archived_packet=None):
        packet,_=build(raw)
        if archived_packet is not None and (type(archived_packet)is not bytes or archived_packet!=packet):
            raise ValueError('archive and original input disagree')
        object.__setattr__(self,'packet',packet)
    def ask(self,q):
        if type(q)is not int or not 1<=abs(q)<=16:
            raise ValueError('q must be an integer tick in ±1 through ±16')
        off=512*(abs(q)-1)
        p=self.packet[off:off+512]
        i=256*(q>0)
        mask,mark=p[i:i+2]
        x=tuple(int.from_bytes(p[j:j+63],'little',signed=True) for j in range(i+2,i+254,63))
        rule='factor' if mark else 'ordinary'
        outcome,words,_=getattr(relay.kernels,rule)(x,mask)
        if outcome=='MORE':
            F=498 if mark else 102
            words,yes,terms=relay.arithmetic.positive(x,F,2,mask)
            rule='fallback'
            if yes:
                outcome='YES'
            elif relay.arithmetic.negative(terms,F,2):
                outcome='IMPOSSIBLE'
            else:
                outcome='HOLD'
                rule='uncertain'
        if outcome!='YES':
            return relay.Answer(outcome,(),rule)
        signed=tuple(w+32768 if w==0 and h<0 else w for w,h in zip(words,x))
        return relay.Answer(outcome,signed,rule)
