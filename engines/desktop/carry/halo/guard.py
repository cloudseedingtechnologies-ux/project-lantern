"""Optional proof from an exact one-dimensional value span. No accuracy
test or direction fitting to an approximate output during preparation.
"""
from collections import Counter
from pathlib import Path
import ast,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import visit,store,prism
from store import M,need,cost
def compile_line():
    p=HERE/'line_kernel.py';tree=ast.parse(p.read_text())
    for i,node in enumerate(tree.body):
        if isinstance(node,ast.FunctionDef):tree.body[i]=M.Instrument().visit(node)
    return compile(ast.fix_missing_locations(tree),str(p),'exec')
LINE=compile_line()
def axis(rows,c):
    groups=store.compress(rows,c)
    d=None
    for _,_,_,*v in groups:
        c.update(Compare=4)
        if not any(v):continue
        if d is None:
            j=next(j for j,w in enumerate(v)if w)
            a=v[j]
            for den in range(1,8):
                trial=tuple(w*den//a for w in v)
                c.update(Mult=12,abs=4,FloorDiv=4,Compare=8)
                if all(abs(h)<=7 and h*a==w*den for h,w in zip(trial,v,strict=True)):
                    d=trial;break
            if d is None:return None
        c.update(Mult=8,Compare=4)
        if any(w*d[j]!=h*v[j]for w,h in zip(v,d,strict=True)):return None
    return d
def add(rows,pkt,n):
    c=Counter(Compare=1)
    d=axis(rows,c)if n else None
    code=sum((w&15)<<(4*j)for j,w in enumerate(d))if d else 0
    out=bytearray(pkt)
    for i in range(12):
        loc=512*i+510
        need(pkt[loc:loc+2]==bytes(2),'reserve')
        out[loc:loc+2]=code.to_bytes(2,'little')
    return bytes(out),dict(extra_estimate=cost(c),extra_units=dict(c),extra_raw_bytes=14336*5*int(n>0),direction=d)
def build(rows,buf):
    pkt,meta=prism.build(rows,buf)
    pk,info=add(rows,pkt,meta['tails'])
    return pk,dict(**info,base=meta,estimate=meta['estimate']+info['extra_estimate'])
def read(pk,buf,q,cap=24576):
    ev=visit.read(pk,buf,q,cap,True,True)
    if ev['denied']or ev['outcome']!='HOLD':return ev
    meter=M.Meter(cap,buf)
    meter.t=ev['units'];meter.cost=ev['credits']
    loc=ev['visits'][0]*512-2
    z=int.from_bytes(pk[loc:loc+2],'little')
    try:
        if meter.op('NotEq',z,0):
            d=tuple(int.from_bytes(bytes([((z>>(4*j))&15)<<4]),'little',signed=True)>>4 for j in range(4))
            prev=ev['trace'][-1]
            need(prev['action']=='tail' and any(d),'second gate')
            f=meter.fn;exec(LINE,f.__dict__)
            ev['attempts']+=1
            cell,nz,left,right,safe=f.tangent(prev['centers'],prev['fraction'],prev['words'],d)
            bad=cell and nz and safe
            neg=dict(rule='exact_span',impossible=bad,cost=meter.cost)
            ev['trace'].append(dict(action='line',direction=d,cell=cell,nonzero=nz,left=left,right=right,
                         words=prev['words'],ok=False,cost=meter.cost,negative=neg))
            ev['negative']=neg
            if bad:ev.update(outcome='IMPOSSIBLE',reason='line')
    except M.Halt:
        ev.update(outcome='HOLD',reason='budget',denied=meter.denied)
    ev['credits']=meter.cost
    return ev
def independent(corners,ev,prism_vote,d,referee):
    # Direction check and cell proof are independently written in rayguard_review.
    # Separately reconstruct the complete bill and response.
    import copy
    want=copy.deepcopy(prism_vote)
    if want['outcome']=='HOLD':
        c=Counter(want['units']);c.update(Compare=1)
        if d:
            prev=want['trace'][-1]
            need(prev['action']=='tail','tail expected')
            k=tuple(-int(u&32767)if u>32767 else u for u in prev['words'])
            cell=all(2*(abs(x-(u<<prev['fraction']))+2)<=1<<prev['fraction']for x,u in zip(prev['centers'],k,strict=True))
            left=100*sum(x*w for x,w in zip(d,k,strict=True))**2
            right=99*sum(x*x for x in d)*sum(y*y for y in k)
            no=referee['check'](corners,d)
            need(no==(bool(any(k))and cell and left<=right),'line proof')
            c.update(Compare=10,LShift=5,Sub=5+sum(x<0 for x in k),abs=4,Add=16,Mult=16)
            neg=dict(rule='exact_span',impossible=no,cost=cost(c))
            want['attempts']+=1
            want['trace'].append(dict(action='line',direction=d,cell=cell,nonzero=any(k),left=left,right=right,
                              words=prev['words'],ok=False,cost=cost(c),negative=neg))
            want['negative']=neg
            if no:want.update(outcome='IMPOSSIBLE',reason='line')
        want.update(credits=cost(c),units=dict(c))
    for k,v in want.items():need(ev[k]==v,'guard '+k)
    need(ev==want,'unexpected fields')
    return True
