"""One arithmetic attempt for the post-score split method after the packet has passed a full seal check."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prepare522 import need,h
import visit,ast
def compile_extra():
    src=HERE/'limbs.py'
    tree=ast.parse(src.read_text())
    for i,n in enumerate(tree.body):
        if isinstance(n,ast.FunctionDef):tree.body[i]=h.M.Instrument().visit(n)
    return compile(ast.fix_missing_locations(tree),str(src),'exec')
K=compile_extra()
def read(pkt,rom,q,cap=24576):
    a,b=h.atlas['_query'](q)
    need(type(cap)is int and 0<=cap<=24576 and len(rom)==69649 and len(pkt)==15872,'arguments')
    m=h.M.Meter(cap,rom)
    f=m.fn;exec(visit.KERNEL,f.__dict__)
    trace=[];visits=[];attempts=0;traffic=0;negative=None;op=m.op
    def done(label,reason,words=()):
        return dict(status='YES'if words else'HOLD',outcome=label,reason=reason,words=words,
                visits=visits,rom_bytes=traffic,opens=[],attempts=attempts,trace=trace,
                negative=negative,units=m.t,credits=m.cost,denied=m.denied)
    try:
        m.tick('rom');traffic=2
        start=2*((a+16)*33+b+16)
        p,t=rom[start:start+2]
        need(1<=p<=31 and t<18,'page')
        page,j=divmod((p-1)*18+t,46);visits.append(page+1)
        rec=pkt[512*page:512*(page+1)]
        k=11*j;tag=rec[k+10];v=int.from_bytes(rec[k:k+10],'little')
        codes=tuple((v>>(20*i))&1048575 for i in range(4))
        long_form=False
        if op('Gt',tag,15):
            need(16<=tag<=61 and 4<=rec[506]<=65 and rec[506]!=64,'marker')
            ident=int.from_bytes(rec[507:509],'little')+tag-16
            w=rec[506]
            long_form=op('Eq',w,65)
            if long_form:w=64
            F=op('min',522,op('Add',op('Mult',8,w),12))
            per=op('FloorDiv',128,w)
            page=12+ident//per;k=4*w*(ident%per)
            need(page<31 and k+4*w<=512,'pointer')
            visits.append(page+1)
            data=pkt[512*page:512*(page+1)]
            X=[]
            for i,low in enumerate(codes):
                high=int.from_bytes(data[k+i*w:k+(i+1)*w],'little',signed=True)
                X.append(op('Add',op('LShift',high,20),low))
            radius=2;mask=0;name='carry'
        else:
            X,radius=f.compact(codes);F=4;mask=tag;name='header'
        attempts=1
        if long_form:
            # Branch uses the already charged format discriminator.
            exec(K,f.__dict__)
            words,ok,terms,high,bound=f.longer(X)
            trace.append(dict(action='split',centers=tuple(X),fraction=F,radius=radius,mask=0,words=words,
                              ok=ok,cost=m.cost,norm=high,limit=bound))
            if ok:return done('YES','split',words)
            rejected,A,B=f.strict(terms)
            negative=dict(rule='tiny_or_distance',impossible=rejected,cost=m.cost,squares=(A,B))
            trace[-1]['negative']=negative
            if rejected:return done('IMPOSSIBLE','split')
            return done('HOLD','uncertain')
        words,ok,terms=f.positive(X,F,radius,mask)
        trace.append(dict(action=name,centers=tuple(X),fraction=F,radius=radius,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return done('YES',name,words)
        need(mask!=15,'zero')
        rejected=f.negative(terms,F,radius)
        negative=dict(rule='tiny_or_distance',impossible=rejected,cost=m.cost)
        trace[-1]['negative']=negative
        if rejected:return done('IMPOSSIBLE',name)
        return done('HOLD','uncertain')
    except h.M.Halt:return done('HOLD','budget')
