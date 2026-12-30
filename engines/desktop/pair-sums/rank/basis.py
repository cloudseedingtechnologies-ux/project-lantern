"""Lossless D64 moment representation on certified bounded domains.
Receives sorted or unsorted scalar keys and masses. No value arrays, output
vectors, side codes, Gram matrices or query data enter the basis choice.
Only use with an authenticated package and a verified preparation process.
"""
import sys, math
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from bank import mono,pack,unpack,lift,need
from latent import powers
from dataclasses import dataclass

def design(keys,masses):
    groups=defaultdict(list)
    for k,m in zip(keys,masses,strict=True):
        need(type(m)==int and 1<=m<=1024,'invalid multiplicity')
        groups[k].append(m)
    need(0<len(keys)<=512 and sum(masses)<=1024,'size caps')
    return [(k,math.gcd(*g),sum(g)) for k,g in sorted(groups.items())]
def columns(layout):
    """Yield sparse integer feature columns. Use the least crowded signs first."""
    rows=[mono(a,4) for (a,s),g,w in layout]
    support=defaultdict(list)
    for i,((a,s),g,w) in enumerate(layout):
        for j,b in lift(s):support[j].append((i,b*g))
    for j in sorted(support,key=lambda k:(k<61,len(support[k]),k)):
        pairs=support[j]
        for t in sorted(range(35),key=lambda t:(sum(powers(4)[t]),t)):
            yield 84+183*t+j,[(i,y*rows[i][t]) for i,y in pairs if rows[i][t]]
    # Major-only rows and any unresolved dependencies.
    big=[mono(a,6) for (a,s),g,w in layout]
    for j in sorted(range(84),key=lambda j:(sum(powers(6)[j]),j)):
        yield j,[(i,g*big[i][j]) for i,(k,g,w) in enumerate(layout) if big[i][j]]
def select(layout,p):
    # A row operation acts on a feature, not on a coordinate. Record the
    # lifting recipe so a right-hand side can be supplied after selection.
    piv={};steps=[];scan=0
    for slot,raw in columns(layout):
        scan+=1
        v={i:x%p for i,x in raw if x%p}
        hist=[]
        while v:
            j=min(v);f=v.pop(j)
            if j not in piv:
                inv=pow(f,-1,p)
                piv[j]=tuple((i,a*inv%p) for i,a in v.items())
                steps.append((slot,j,inv,tuple(hist)))
                if len(piv)==len(layout):
                    return piv,steps,scan
                break
            hist.append((j,f))
            for i,b in piv[j]:
                z=(v.get(i,0)-f*b)%p
                if z:v[i]=z
                else:v.pop(i,None)
    return None

def choose(layout):
    width=max(32*(m//g) for k,g,m in layout)
    for p in (37,41,43,47,53,59,61,67,71,73,79,83,89,97,131,257,521,1031,2053,4099,8209,16411,32771,65537):
        if p<=width or any(g%p==0 for k,g,m in layout):continue
        result=select(layout,p)
        if result:return Basis(layout,p,*result)
    return None

def fixed_length(q):
    return ((q-1).bit_length()+7)//8
def encode_vec(row,p):
    # 64 digits in little-endian base p.
    v=0
    for x in reversed(row):
        v=p*v+x%p
    return v.to_bytes(fixed_length(p**64),'little')
def decode_vec(buf,p):
    v=int.from_bytes(buf,'little')
    out=[]
    for i in range(64):v,d=divmod(v,p);out.append(d)
    need(v==0,'noncanonical padding')
    return out

@dataclass
class Basis:
    layout:list
    p:int
    piv:dict
    steps:list
    scan:int
    @property
    def width(self):return fixed_length(self.p**64)
    def store(self,blobs):
        need(len(blobs)==6489,'D64 count')
        return self.p.to_bytes(3,'little')+b''.join(encode_vec(unpack(blobs[j],65)[1:],self.p)
                                                    for j,*rest in self.steps)
    def restore(self,packet):
        p=self.p;w=self.width
        need(type(packet)==bytes and packet[:3]==p.to_bytes(3,'little') and len(packet)==3+w*len(self.steps),'bad packet')
        right={}
        for t,(_,j,inv,hist) in enumerate(self.steps):
            lo=3+t*w
            x=decode_vec(packet[lo:lo+w],p)
            for k,f in hist:
                x=[a-f*b for a,b in zip(x,right[k],strict=True)]
            right[j]=[y*inv%p for y in x]
        for i in reversed(range(len(self.steps))):
            x=right[i]
            for k,f in self.piv[i]:
                x=[a-f*b for a,b in zip(x,right[k],strict=True)]
            right[i]=[(y+p//2)%p-p//2 for y in x]
        out=[]
        for i,(k,g,m) in enumerate(self.layout):
            vals=[g*q for q in right[i]]
            need(max(map(abs,vals))<=16*m,'coordinate outside range')
            out.append((k,m,tuple(vals)))
        return out
def regenerate(data):
    """Rebuild ALL 64 value lanes and the known mass lane from weighted sums."""
    words=[0]*6489
    for (a,s),m,v in data:
        blob=pack([m,*v])
        for t,x in enumerate(mono(a,6)):words[t]+=x*blob
        ax=lift(s)
        for t,x in enumerate(mono(a,4)):
            if x:
                for j,y in ax:words[84+183*t+j]+=x*y*blob
    return words

def direct(layout,data):
    """Competing representation from normalized totals, including each key's gcd."""
    out=bytearray()
    for (k,g,m),(name,w,v) in zip(layout,data,strict=True):
        need((k,m)==(name,w) and all(x%g==0 and abs(x)<=16*m for x in v),'layout')
        out+=encode_vec([x//g for x in v],32*(m//g)+1)
    return bytes(out)
def undirect(layout,packet):
    out=[];offset=0
    for k,g,m in layout:
        b=32*(m//g)+1;w=fixed_length(b**64)
        need(offset+w<=len(packet),'missing total')
        x=decode_vec(packet[offset:offset+w],b)
        out.append((k,m,tuple(g*((y+b//2)%b-b//2) for y in x)))
        offset+=w
    need(offset==len(packet),'extra data')
    return out
