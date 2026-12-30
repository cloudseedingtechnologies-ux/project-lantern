"""Tide assistant for a short projection support, possibly after integer shearing.
The existing Stripe sign engine is unchanged. Carry the basis in the first nibble.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'stripe_study/deliver'))
import stripe
c=stripe.c
from stripe import need
from stripe_core import ck
# (swapped, p) encodes X=x+p*y-offset and Y=y, after the optional swap.
BASES=((False,0),(True,0),(False,1),(False,-1),(False,2),(False,-2),
       (True,2),(True,-2),(False,3),(False,-3),(True,3),(True,-3))
class Cache(c.shore.beam.power.Lookup):
    """Read each immutable underlying factor block once. No second limb cache."""
    def get(self,i):
        n=len(self.bank)//103;g=i>>2;k=83*n+80*g
        t=self.block(n+g,k,min(80,len(self.bank)-k))
        v=self.block(i,83*i,83)
        j=(i&3)*20
        return int.from_bytes(v[51:]+t[j:j+20],'little'),int.from_bytes(v[:51],'little')

def screen(op,source):
    trials=[(j,set())for j in range(2,len(BASES))]
    for x,y,_ in source():
        keep=[]
        for j,seen in trials:
            swap,p=BASES[j]
            u,v=(y,x)if swap else(x,y)
            h=op('Add',u,op('Mult',p,v))
            if op('Eq',int(h in seen),0):
                seen.add(h)
                op('Add',0,1)
            if op('LtE',len(seen),8):keep.append((j,seen))
        trials=keep
        if not trials:break
    for j,s in trials:
        lo=1024;hi=-1024
        for h in s:
            if op('Lt',h,lo):lo=h
            if op('Gt',h,hi):hi=h
        if op('LtE',op('Sub',hi,lo),256):return j,op('Add',lo,128)
    return None,0
def make_relation(s,engine,budget):
    r,k,_=c.BANKS[engine]
    need(type(s)is ck.Seal and s.used==c.data_end(s.packet)and 0<=budget<=c.LIMIT,'relation')
    m=r.Meter(budget);op=m.op;beam=r.beam;rom=Cache(beam.public(),m)
    scans=0
    def source():
        nonlocal scans
        scans+=1
        return ck.decode(s.packet)
    capacity=min(96-6*(s.packet[7]>>3),15*512-s.used)
    note={};relation=b'';code=None;shift=0
    try:
        if op('Eq',s.fixed,15):state='fixed'
        elif op('Lt',capacity,5):state='no room'
        else:
            if op('LtE',s.light,8):code=0
            else:code,shift=screen(op,source)
            if code is None:state='no stripe'
            else:
                transpose,p=BASES[code]
                def sites():
                    for x,y,row in source():
                        if p:
                            if transpose:x,y=y,x
                            x=op('Sub',op('Add',x,op('Mult',p,y)),shift)
                        yield x,y,row
                swap,dim,sums,anchors=c.axis(m,sites,s.fixed)
                need(not p or not swap,'axis')
                if not p:code=int(swap)
                note.update(dim=dim,sums=sums,swapped=swap,basis=code,shift=shift)
                col,n=c.collapse(m,sites,beam,k,rom,swap,anchors)
                note['groups']=n
                status=c.contacts(m,beam,k,rom,col,anchors,note)
                # Release the column work area and all the loaded blocks before exact scans.
                del col
                rom.seen.clear()
                c.exact_ties(m,sites,swap,anchors,status,note)
                relation=c.encode(m,swap,anchors,status,capacity,note)
                if relation:relation=bytes([(code<<4)|(relation[0]&15)])+relation[1:]
                state='ready'if relation else 'no room'
    except r.Stop:
        state='setup limit';relation=b''
    a=s.used
    if relation:
        need(not any(s.packet[a:a+len(relation)]),'slack')
        t=s.packet[:a]+relation+s.packet[a+len(relation):]
        s=s._replace(packet=t,digest=c.sha(t),used=a+len(relation))
    return s,dict(status=state,fee=m.credits,denied=m.denied,width=m.width,mult=m.mul_width,
        scans=scans,source_reads=scans*512*((a+511)//512),public_reads=rom.size,loads=rom.count,
        bytes=len(relation),old_bytes=6*(s.packet[7]>>3),used=s.used,packet=s.digest,notes=note)

def decode(s):
    k=c.data_end(s.packet)
    code=s.packet[k]>>4
    swap,p=BASES[code]
    # Structural view. Normalize only the first four bits to use the Stripe decoder.
    tag=(s.packet[k]&15)|64
    plain=s._replace(packet=s.packet[:k]+bytes([tag])+s.packet[k+1:])
    return swap,p,c.decode(plain)[1]
def correction(op,t,a,b,f,centers,words,risk):
    swap,p,table=t
    if swap:a,b=b,a
    if p:
        b=op('Sub',b,op('Mult',p,a))
        if op('Gt',op('abs',a),15):return words,risk,()
    return stripe.correction(op,(False,table),a,b,f,centers,words,risk)
from types import SimpleNamespace,FunctionType
ask=FunctionType(stripe.ask.__code__,dict(stripe.ask.__globals__,
      c=SimpleNamespace(data_end=c.data_end,decode=decode),correction=correction),
      'tide_ask',stripe.ask.__defaults__,stripe.ask.__closure__)
