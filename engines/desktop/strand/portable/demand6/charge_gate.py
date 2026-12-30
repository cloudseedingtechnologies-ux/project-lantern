"""Independent ordered numerical debit model for the portable Factor498 query."""
from collections import Counter
import operator

PRICE=dict(Add=1,Sub=1,USub=1,Mult=2,FloorDiv=8,RShift=1,LShift=1,
           BitAnd=1,abs=1,min=1,max=1,bit_length=1,Compare=1,isqrt=64,
           rom=4,wide=2)
OPS={'Add':operator.add,'Sub':operator.sub,'USub':operator.neg,'Mult':operator.mul,
     'RShift':operator.rshift,'LShift':operator.lshift,'BitAnd':operator.and_,
     'abs':abs,'max':max,'bit_length':int.bit_length,'Eq':operator.eq,
     'NotEq':operator.ne,'Lt':operator.lt,'Gt':operator.gt,'LtE':operator.le,
     'GtE':operator.ge}


class Stop(Exception):pass


class Meter:
    def __init__(self,cap):
        self.cap=cap
        self.units=Counter({k:0 for k in PRICE})
        self.credits=0
        self.denied=None
        self.width=0
        self.mul_width=0

    def debit(self,k):
        if self.credits+PRICE[k]>self.cap:
            self.denied=k
            raise Stop
        self.units[k]+=1
        self.credits+=PRICE[k]

    def op(self,key,*args):
        n=max(x.bit_length()for x in args)
        if key=='max':
            for _ in range(len(args)-2):self.debit('max')
        self.debit(key if key in PRICE else 'Compare')
        mult=key=='Mult'
        if n>511 or (mult and sum(x.bit_length()for x in args)>511):self.debit('wide')
        if mult:
            if n>511:raise ArithmeticError('multiplier')
            self.mul_width=max(n,self.mul_width)
        y=OPS[key](*args)
        if y.bit_length()>1023:raise ArithmeticError('result')
        self.width=max(y.bit_length(),self.width)
        return y


def _ordinary(X,mask,op):
    if op('Eq',mask,15):return 'YES',(0,0,0,0)
    peak=op('max',*(op('abs',x)for x in X))
    if op('LtE',op('Add',peak,2),op('LShift',1,101)):return 'IMPOSSIBLE',()
    if not op('GtE',peak,op('LShift',15,102)):return 'MORE',()
    words=[]
    for i,t in enumerate(X):
        if op('BitAnd',mask,op('LShift',1,i)):
            words.append(0)
            continue
        x=op('abs',t)
        p=op('max',0,op('Sub',op('bit_length',x),110))
        s=op('Add',p,102)
        bias=op('Sub',op('LShift',1,op('Sub',s,1)),1)
        a=op('Add',x,bias)
        odd=op('BitAnd',op('RShift',x,s),1)
        n=op('RShift',op('Add',a,odd),s)
        w=op('Add',op('LShift',p,7),n)
        if op('Lt',t,0)and op('NotEq',w,0):w=op('Add',w,32768)
        words.append(w)
    return 'YES',tuple(words)


def _factor(X,mask,op):
    half=op('Sub',op('LShift',1,497),1)
    words=[]
    total=0
    for i,t in enumerate(X):
        if op('BitAnd',mask,op('LShift',1,i)):
            words.append(0)
            continue
        x=op('abs',t)
        y=op('Add',x,half)
        odd=op('BitAnd',op('RShift',x,498),1)
        n=op('RShift',op('Add',y,odd),498)
        neg=op('Lt',t,0)and op('NotEq',n,0)
        words.append(op('Add',n,32768) if neg else n)
        dev=op('Mult',10,op('Sub',x,op('LShift',n,498)))
        b=op('Sub',dev,x)
        c=op('Add',dev,x)
        total=op('Add',total,op('Mult',b,c))
    radius=op('LShift',1073,498)
    if op('LtE',total,op('USub',radius)):return 'YES',tuple(words)
    if op('Gt',total,radius):return 'IMPOSSIBLE',()
    return 'MORE',()


def _fallback(X,f,mask,op):
    pad=op('Mult',99,2)
    words=[]
    terms=[]
    left=right=0
    for i,t in enumerate(X):
        if op('BitAnd',mask,op('LShift',1,i)):
            words.append(0)
            continue
        x=op('abs',t)
        p=op('max',0,op('Sub',op('Sub',op('bit_length',x),f),8))
        shift=op('Add',p,f)
        n=op('RShift',x,shift)
        rest=op('LShift',op('Sub',x,op('LShift',n,shift)),1)
        step=op('LShift',1,shift)
        if op('Gt',rest,step) or (op('Eq',rest,step)and op('BitAnd',n,1)):
            n=op('Add',n,1)
        w=op('Add',op('LShift',p,7),n)
        if op('Lt',t,0)and op('NotEq',w,0):w=op('Add',w,32768)
        words.append(w)
        z=op('LShift',n,shift)
        terms.append((x,z))
        h=op('Mult',10,z)
        d=op('Add',op('abs',op('Sub',op('Mult',99,x),op('Mult',10,h))),pad)
        left=op('Add',left,op('Mult',d,d))
        right=op('Add',right,op('Mult',h,h))
    if op('LtE',left,right):return 'YES',tuple(words),'fallback'
    edge=op('LShift',1,op('Sub',f,1))
    lo=hi=0
    zero=True
    for x,z in terms:
        d=op('Mult',10,op('max',0,op('Sub',op('abs',op('Sub',x,z)),2)))
        y=op('Add',x,2)
        lo=op('Add',lo,op('Mult',d,d))
        hi=op('Add',hi,op('Mult',y,y))
        if op('Gt',y,edge):zero=False
    if zero or op('Gt',lo,hi):return 'IMPOSSIBLE',(),'fallback'
    return 'HOLD',(),'uncertain'


def gate(X,F,mask,cap=24576,address=1):
    """Meter a prevalidated single numerical box including any paid fallback."""
    if type(cap)is not int or not 0<=cap<=24576:raise ValueError('cap')
    if not (0<=mask<=15 and F in (102,498) and len(X)==4):raise ValueError('box')
    m=Meter(cap)
    route='factor' if F==498 else 'ordinary'
    count=1
    first=None
    try:
        short=_factor if F==498 else _ordinary
        outcome,words=short(X,mask,m.op)
        first=m.credits
        if outcome=='MORE':
            count=2
            outcome,words,route=_fallback(X,F,mask,m.op)
    except Stop:
        route='budget'
        outcome='HOLD'
        words=()
    return dict(outcome=outcome,status='YES'if outcome=='YES'else'HOLD',words=words,
                reason=route,credits=m.credits,units=dict(m.units),attempts=count,
                denied=m.denied,visits=[address],opens=[],table_bytes=0,
                peak_result=m.width,peak_multiplier=m.mul_width,first_cost=first)


def query(packet,q,cap=24576):
    """Precondition: exact previously validated Duplex packet. No raw data access."""
    if type(q)is not int or not 1<=abs(q)<=16:raise ValueError('query')
    if len(packet)!=15872:raise ValueError('packet')
    p=512*(abs(q)-1)+256*(q>0)
    mask,mark=packet[p:p+2]
    if mask>15 or mark>1:raise ValueError('header')
    centers=tuple(int.from_bytes(packet[i:i+63],'little',signed=True)for i in range(p+2,p+254,63))
    return gate(centers,498 if mark else 102,mask,cap,abs(q))
