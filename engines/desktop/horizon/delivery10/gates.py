"""Orthogonal exploratory gate study. Operates only on the recorded Lift stages.
Neither direction-proof decisions nor selection are changed in the primary trial.
"""
from pathlib import Path
from collections import Counter
from types import FunctionType
import hashlib,json,lzma,sys
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'horizon_fix'))
import reach,scatter as sc
from spectrum import Meter,need
from assay import get,listing,sha,dumps,tag
def table(n):return {f:n<<(f-32)for f in sc.PREC}
A,B=table(41150521332),table(3904515723)
LI,RI=table(37857645140),table(40232669333)
L1,R1=table(5206020965),table(7528881875)
L2,R2=table(10412041930),table(11026970317)
TU={f:1<<min(f,240)for f in sc.PREC}
TOL={(f,k):1024<<min(f,k)for f in sc.PREC for k in (240,501)}
ref=sc.decide
def swap(fn,**kw):return FunctionType(fn.__code__,dict(fn.__globals__,**kw),fn.__name__,fn.__defaults__,fn.__closure__)
tight=swap(ref,BIG=A,TINY=B)
def factor(op,ts,f,signs,guard,bands=False,cut=240):
    xs=[op('abs',v)for v in ts]
    p=op('max',*xs)
    big=op('GtE',p,A[f])
    if not big:
        if op('LtE',op('Add',p,2),B[f]):return 'IMPOSSIBLE',(),'tiny',False
        if bands:
            if op('GtE',p,LI[f])and op('LtE',p,RI[f]):big=True
            elif op('GtE',p,L1[f])and op('LtE',p,R1[f]):return 'IMPOSSIBLE',(),'one',False
            elif op('GtE',p,L2[f])and op('LtE',p,R2[f]):return 'IMPOSSIBLE',(),'two',False
    Y=[];W=[];risk=0
    for j,x in enumerate(xs):
        n,w,h=sc.round_word(op,x,ts[j],f,big,guard and signs[j])
        W.append(w);Y.append(n)
        if h:risk|=1<<j
    if big:return 'YES',tuple(W),'peak',risk
    total=0
    for x,n in zip(xs,Y):
        a=op('RShift',x,f-cut)if f>cut else x
        r=op('Sub',a,op('LShift',n,min(f,cut)))
        b=op('Mult',r,10)
        total=op('Add',total,op('Mult',op('Sub',b,a),op('Add',b,a)))
    if op('LtE',total,-TOL[f,cut]):return 'YES',tuple(W),'factor',risk
    if op('GtE',total,TOL[f,cut]):return 'IMPOSSIBLE',(),'negative',False
    return 'HOLD',(),'overlap',False
def backstop(fn):
    def run(*a):
        y,w,z,r=fn(*a)
        if y!='HOLD':return (y,w,z,r)
        y,w,z,r=tight(*a)
        return (y,w,'back_'+z,r)
    return run
def full(*a):return factor(*a,bands=True)
def check_bounds():
    # Inward rounding by one 2^-32 tick would be unnecessary.
    u=1<<105
    a=A[105]
    for n,left,right in ((9,LI[105],RI[105]),(10,a,21*u//2)):
        def bound(p):
            return 4*(100*(abs(p-n*u)+2)**2-(p-2)**2)+3*(99*u*u+1600*u)
        need(bound(left)<0 and bound(right)<0,'upper')
    for k,l,r in ((1,L1[105],R1[105]),(2,L2[105],R2[105])):
        def gap(v,n):return 99*(100*(v-n*u)**2-v*v)-300*k*k*u*u
        need(2*l<(2*k+1)*u<2*r and gap(l-2,k)>0 and gap(r+2,k+1)>0,'lower')
    need(11*B[105]<10*u,'tiny')
def strong(*a):return factor(*a,cut=501)
def bench(path):
    check_bounds()
    doc=get(path/'receipt.json');need(listing(path)==doc['files'],'input manifest')
    compare=dict(original=ref,threshold=tight,factor=factor,bands=full,strong=strong,guard240=backstop(factor),guard501=backstop(strong))
    h=hashlib.sha256()
    t={k:Counter()for k in compare}
    with lzma.open(path/'ledger.jsonl.xz','rt')as f:
        for m in map(json.loads,(path/'streams.jsonl').read_text().splitlines()):
            for i in range(1,m['planner']['horizon']+1):
                r=json.loads(next(f))
                need(r['index']==i and r['id']==m['id'],'join')
                if not m['compact']:continue
                fixed=m['compact']['fixed']
                for j,(F,dots,ts,hit,out,w,route,risk) in enumerate(r['stage']['stages']):
                    if not any(hit):continue
                    args=(ts,F,[u and not fixed&(1<<k)for k,u in enumerate(hit)],True)
                    for k,g in compare.items():
                        meter=Meter(4096)
                        y,words,kind,mask=g(meter.op,*args);fee=meter.credits
                        need(meter.mul_width<=511 and meter.width<=1023,'width')
                        if k=='original':
                            need((y,list(words),kind,mask)==(out,w,route,risk),'source')
                            base=fee
                        c=t[k]
                        c['stages']+=1;c[kind]+=1;c['credits']+=fee
                        c['saved']+=base-fee;c['costlier']+=int(fee>base)
                        c['cheaper']+=int(fee<base)
                        c['fee_peak']=max(c['fee_peak'],fee)
                        c['penalty']=max(c['penalty'],fee-base)
                        if y=='HOLD':
                            c['unresolved']+=1;c['lost']+=int(out!='HOLD');c['lost_F'+str(F)]+=int(out!='HOLD')
                        else:
                            need((y=='YES')==(r['truth']=='POSSIBLE'),'truth')
                            if out!='HOLD':need((y,list(words),mask)==(out,w,risk),'changed')
                            else:c['recovered']+=1
                        h.update(bytes.fromhex(tag([r['id'],i,j,k,y,words,kind,mask,fee,meter.width,meter.mul_width])))
        need(not f.read(),'remaining')
    return dict(input=sha((path/'receipt.json').read_bytes()),summary=t,digest=h.hexdigest())
if __name__=='__main__':
    for p in sys.argv[1:]:print(dumps(bench(Path(p))),flush=True)
