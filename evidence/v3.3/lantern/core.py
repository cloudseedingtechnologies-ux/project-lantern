"""Locked arms. Same Q480 signed diagnostic on all three. Structural packing costs are separate."""
from pathlib import Path
import sys,types,hashlib,runpy,struct,json
R=Path(__file__).resolve().parent
D=R/'vendor'
sys.path[:0]=[str(R),str(D/'strand7'),str(D/'eager6')]
import wire,tariff,branch,bill,charge_gate as gate,eager,eager_bill,eager_meter
import cache32 as C,word60 as W
Q=C.Q
B,S,T=methods=('Branch102','Strand','EagerReuse')
def need(x,msg):
    if not x:raise ValueError(msg)
def h(b):return hashlib.sha256(b).hexdigest()
def cases(seed=None):
    if seed is None:seed=bytes.fromhex(json.loads((R/'draw.json').read_text())['seed'])
    yield from runpy.run_path(str(R/'fresh/generate.py'))['streams'](seed)
def schedules(order):
    return [('draw',order),('hot',order[:4]*8),('bursts',tuple(order[j//8*4+(j%4)] for j in range(32))),('sorted',Q)]
class Tap:
    def _group(self,b):
        self.g=branch.relay._group(b)
        return self.g
    def __getattr__(self,k):return getattr(branch.relay,k)
class Mirror:
    def __init__(self,t):self.relay=t
    def __getattr__(self,k):return getattr(branch,k)
def direct(raw,m):
    return (wire.seal if m==S else eager.seal if m==T else branch.seal)(raw)
def seal(raw,m):
    # Equivalent copy of each locked seal with a tap on its single group pass.
    f=wire.seal if m==S else eager.seal if m==T else branch.seal
    t=Tap()
    g=dict(f.__globals__,relay=t,branch=Mirror(t))
    p=types.FunctionType(f.__code__,g,f.__name__,f.__defaults__)(raw)
    a=b''.join(v.to_bytes(3,'little',signed=True) for row in t.g for v in row[1:])
    need(len(a)==3084 and len(p)==15872 and not any(p[8192:]),'packet')
    return p[:8192]+a+p[11276:]
def box(pk,m,q):
    need(type(q)is int and q in Q,'q')
    if m==B:return branch._box(pk,q,B)[:3]
    if m==S:return wire.box(pk,q,S)[:3]
    need(m==T,'engine')
    i=(abs(q)-1)*512
    row=pk[i:i+512];i=256*(q>0)
    mask,mark=row[i:i+2]
    return tuple(int.from_bytes(row[j:j+63],'little',signed=True) for j in range(i+2,i+254,63)),498 if mark else 102,mask
def result(pk,m,q):
    x,f,mask=box(pk,m,q)
    v=branch._evaluate(x,f,mask)
    if v.outcome=='YES':return 'YES',v.words
    if v.outcome=='IMPOSSIBLE':
        try:return 'IMPOSSIBLE',diagnostic(x,f,mask,pk,q)
        except ArithmeticError:return 'HOLD',None
    return 'HOLD',None
def priced(pk,m,q,cap=24576):
    return (bill.charged(pk,q,m,cap) if m==B else tariff.charged(pk,q,m,None,cap) if m==S else eager_bill.measure(pk,q,cap))
def decide(raw,m):
    if m==B:
        p,c=bill.setup(raw,B)
        fee=sum(v[0]!=0 for v in branch.relay._group(raw)[:128])
        return p,dict(c,setup=c['credits']+fee,index_fee=fee,bytes_used=c['length'],setup_div=0)
    if m==S:
        p,c=tariff.setup(raw,S)
        return p,dict(c,setup_div=0)
    c=eager_meter.measure(raw)
    return eager.seal(raw),dict(c,bytes_used=8192,pages=16,setup=c['credits'],setup_div=c['public_reads']+8*c['marks']+4*c['scans'])

def certificate():
    """Offline proof obligations for the 16 public increments. Never used to infer a decision."""
    s=runpy.run_path(str(R/'fresh/second.py'))
    for q in range(1,17):
        x=branch._STEPS[q-1]>>176
        l,u=s['weight'](q)
        need((x<<480)<=l<=u<=((x+2)<<480),'public increment')
    need(256*(2*6561+1)*6561*(1<<18)<1<<64,'error budget')
def diagnostic(x,f,mask,pk,q,meter=None):
    op=meter.op if meter else (lambda k,*a:gate.OPS[k](*a))
    req=[];words=[]
    bias=op('Sub',op('LShift',1,op('Sub',f,1)),1)
    for i,t in enumerate(x):
        if op('BitAnd',mask,op('LShift',1,i)):words.append(0);continue
        u=op('abs',t)
        n=op('RShift',op('Add',op('Add',u,bias),op('BitAnd',op('RShift',u,f),1)),f)
        dist=op('abs',op('Sub',u,op('LShift',n,f)))
        if op('Gt',n,10) or op('GtE',op('Add',dist,2),op('Add',bias,1)):raise ArithmeticError('uncertain negative cell')
        if op('LtE',u,2):req.append(i)
        words.append(op('Add',n,32768) if op('Lt',t,0) else n)
    if req:
        if meter:meter.debit('rom')
        step=op('RShift',branch._step(op('abs',q)),176)
        rev=op('Lt',q,0)
        signed=[0]*4
        w=op('LShift',1,480)
        if isinstance(pk,list):
            table=[[0]*4]*257
            for key,t in pk:table[key]=t[1:]
            aux=b''.join(v.to_bytes(3,'little',signed=True) for row in table for v in row)
        else:aux=pk[8192:11776]
        for i in range(257):
            j=12*(256-i if rev else i)
            for lane in req:
                k=j+lane*3
                val=int.from_bytes(aux[k:k+3],'little',signed=True)
                signed[lane]=op('Add',signed[lane],op('Mult',val,w))
            w=op('RShift',op('Mult',w,step),480)
        for lane in req:
            if op('LtE',op('abs',signed[lane]),1<<64):raise ArithmeticError('uncertain zero sign')
            words[lane]=32768 if op('Lt',signed[lane],0)else 0
    return tuple(words)
