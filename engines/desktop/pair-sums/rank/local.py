"""Small signed-axis blocks. They save work, not information."""
from basis import *
from dataclasses import dataclass
def independent(vectors,n,p):
    """Choose a square minor and return its inverse in column-index order."""
    pivots={};slots=[]
    for slot,row in vectors:
        coeff=[0]*n;coeff[len(pivots)]=1
        x=[v%p for v in row]+coeff
        for i,v in enumerate(x[:n]):
            factor=x[i]
            if factor==0:continue
            if i in pivots:
                x=[(a-factor*b)%p for a,b in zip(x,pivots[i])]
            else:
                inv=pow(factor,-1,p)
                pivots[i]=[a*inv%p for a in x]
                slots.append(slot)
                break
        if len(pivots)==n:break
    if len(pivots)<n:return None
    for j in reversed(range(n)):
        for i in range(j):
            w=pivots[i][j]
            if w:pivots[i]=[(a-w*b)%p for a,b in zip(pivots[i],pivots[j])]
    return slots,[pivots[t][n:] for t in range(n)]

def blocks(layout,p):
    sparse=defaultdict(dict)
    for i,((a,s),g,m) in enumerate(layout):
        for j,b in lift(s):sparse[j][i]=b*g
    basis=[mono(a,4) for (a,s),g,m in layout]
    groups=[];solved=set()
    def attempt(support,ax,major=False):
        cols=[i for i in support if i not in solved]
        if not cols or len(cols)>(84 if major else 35):return False
        known=[i for i in support if i in solved]
        powers_table=[mono(a,6) for (a,s),g,m in layout] if major else basis
        z=6 if major else 4
        rows=sorted(range(84 if major else 35),key=lambda t:(sum(powers(z)[t]),t))
        q=independent(((t,[powers_table[i][t]*support[i] for i in cols]) for t in rows),len(cols),p)
        if q is None:return False
        ts,inverse=q
        entries=[]
        for t in ts:
            prev=[(i,(support[i]*powers_table[i][t])%p) for i in known if powers_table[i][t]]
            entries.append((t if major else 84+t*183+ax,prev))
        groups.append((cols,entries,inverse))
        solved.update(cols)
        return True
    while sparse:
        remaining=sorted(sparse,key=lambda j:(j<61,len(sparse[j].keys()-solved),j))
        progress=False
        for j in remaining:
            if all(i in solved for i in sparse[j]):del sparse[j]
            elif attempt(sparse[j],j):del sparse[j];progress=True
        if not progress:break
    if len(solved)<len(layout):attempt({i:g for i,(_,g,m) in enumerate(layout)},-1,True)
    return Local(layout,p,groups) if len(solved)==len(layout) else None

def choose_fast(layout):
    # Two fast widths for these data. A refusal is safer than a truncated lane.
    w=max(32*(m//g) for k,g,m in layout)
    for p in (37,41,67,71):
        if p<=w or any(not g%p for k,g,m in layout):continue
        result=blocks(layout,p)
        if result:return result
    return None

@dataclass
class Local:
    layout:list
    p:int
    groups:list
    @property
    def width(self):return fixed_length(self.p**64)
    def slots(self):return [slot for _,entries,_ in self.groups for slot,_ in entries]
    def store(self,blobs):
        need(len(blobs)==6489,'D64 length')
        return self.p.to_bytes(3,'little')+b''.join(encode_vec(unpack(blobs[j],65)[1:],self.p) for j in self.slots())
    def restore(self,packet):
        p=self.p;w=self.width
        need(type(packet)==bytes and packet[:3]==p.to_bytes(3,'little') and
             len(packet)==3+w*len(self.layout),'bad packet')
        at=3
        values={}
        # Pack each residue vector with sufficient spacing. Nonnegative phase
        # sums never reach 512 * 70**2 + 71 < 2**22 per lane.
        bound=len(self.layout)*(p-1)**2+p
        width=bound.bit_length()
        mask=(1<<width)-1
        shifts=[j*width for j in range(64)]
        def mod(a):
            return [((a>>shift)&mask)%p for shift in shifts]
        for cols,features,inverse in self.groups:
            right=[]
            for slot,known in features:
                raw=decode_vec(packet[at:at+w],p);at+=w
                value=pack(raw,width)
                if known:value=pack(mod(value+sum((p-v)*values[i] for i,v in known if v)),width)
                right.append(value)
            for i,row in zip(cols,inverse,strict=True):
                values[i]=pack(mod(sum(x*v for x,v in zip(right,row,strict=True) if v)),width)
        out=[]
        for i,(k,g,m) in enumerate(self.layout):
            z=tuple(g*((x+p//2)%p-p//2) for x in mod(values[i]))
            need(max(map(abs,z))<=16*m,'coordinate outside range')
            out.append((k,m,z))
        need(at==len(packet),'unused measurements')
        return out
