"""Online read. A well-sealed and integrity-checked packet is a precondition."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from store import M,atlas,need

def code():
    p=HERE/'arithmetic.py'
    tree=ast.parse(p.read_text())
    for i,n in enumerate(tree.body):
        if isinstance(n,ast.FunctionDef):tree.body[i]=M.Instrument().visit(n)
    return compile(ast.fix_missing_locations(tree),str(p),'exec')
KERNEL=code()
def read(tree,buf,q,cap=24576,jump=False,prism=False):
    a,b=atlas['_query'](q)
    need(type(cap)is int and 0<=cap<=24576 and type(jump)is bool and type(prism)is bool,'argument')
    need(len(tree)==15872 and len(buf)==69649,'wire')
    meter=M.Meter(cap,buf)
    f=meter.fn
    exec(KERNEL,f.__dict__)
    visits=[];trace=[];traffic=0;negative=None;attempts=0
    def done(outcome,reason,words=()):
        return dict(status='YES'if words else'HOLD',outcome=outcome,reason=reason,words=words,
                    rom_bytes=traffic,visits=visits,opens=[],attempts=attempts,trace=trace,negative=negative,
                    units=meter.t,credits=meter.cost,denied=meter.denied)
    def vote(tag,x,F,r,mask):
        nonlocal attempts,negative
        attempts+=1
        words,ok,terms=f.positive(x,F,r,mask)
        trace.append(dict(action=tag,centers=tuple(x),fraction=F,radius=r,mask=mask,words=words,ok=ok,cost=meter.cost))
        negative=None
        if ok:return done('YES',tag,words)
        need(mask!=15,'empty failure')
        no=f.negative(terms,F,r)
        negative=dict(rule='tiny_or_distance',impossible=no,cost=meter.cost)
        trace[-1]['negative']=negative
        if no:return done('IMPOSSIBLE',tag)
        return None
    op=meter.op
    try:
        meter.tick('rom');traffic=2
        w=2*((a+16)*33+b+16)
        slot,col=buf[w:w+2]
        need(1<=slot<=31 and col<18,'ROM reference')
        i=(slot-1)*18+col
        page,index=divmod(i,46)
        visits.append(page+1)
        row=tree[page*512:page*512+512]
        p=11*index;mark=row[p+10]
        need(mark<=244,'mark')
        tail=op('Gt',mark,15)
        if not tail or not jump:
            u=int.from_bytes(row[p:p+10],'little')
            X,r=f.compact(tuple((u>>(20*i))&1048575 for i in range(4)))
            answer=vote('header',X,4,r,0 if tail else mark)
            if answer:return answer
        if tail:
            if prism:
                need(16<=mark<=61 and 4<=row[506]<=42,'prism pointer')
                j=int.from_bytes(row[507:509],'little')+mark-16
                width=row[506]
                F=op('min',326,op('Sub',op('Mult',8,width),8))
                n=op('FloorDiv',128,width)
            elif op('Lt',mark,73):j,width,F,n=mark-16,42,326,3
            elif op('Lt',mark,149):j,width,F,n=mark-73,32,248,4
            elif op('Lt',mark,244):j,width,F,n=mark-149,25,192,5
            else:j,width,F,n=i,4,24,32
            page=12+j//n;off=4*width*(j%n)
            need(page<31 and off+4*width<=512,'record')
            visits.append(page+1)
            row=tree[page*512:page*512+512]
            X=[int.from_bytes(row[off+k*width:off+(k+1)*width],'little',signed=True)for k in range(4)]
            answer=vote('tail',X,F,2,0)
            if answer:return answer
        return done('HOLD','uncertain')
    except M.Halt:return done('HOLD','budget')
