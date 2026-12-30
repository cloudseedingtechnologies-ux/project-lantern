"""Short, strong and guarded address readers. Only the live numerical meter can issue an answer."""
from pathlib import Path
import sys,ast
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import spectrum as spec,compact as ck,scatter
from spectrum import old,need,sha,Meter,Stop
MODES=('Light','Mono','Plain','Lift')
def plain_function():
    path=D/'scatter.py'
    v=ast.fix_missing_locations(old._Unprice().visit(ast.parse(path.read_text())))
    space={}
    exec(compile(v,str(path),'exec'),space)
    return space['run']
PLAIN=plain_function()
def ceiling(s,t):
    if t['zero_prefix']:return 4
    p=t['bins'];v=7*s.n+20*p*int(t['can_prove'])
    return v+{(105,):14*p+1100,(348,):19*p+1250,(532,):49*p+2050,
         (105,348):33*p+2200,(105,532):63*p+3000}[t['plan']]
def ask(s,a,b,mode='Lift',cap=ck.CAP,timing=False):
    need(type(s)is ck.Seal and type(mode)is str and mode in MODES,'sealed mode')
    need(type(a)is type(b)is int and 1<=abs(a)+abs(b)<=16,'signed query')
    need(type(cap)is int and 0<=cap<=ck.CAP,'online price')
    m=Meter(cap)
    bank=spec.Reader(spec.public(),None if timing else m)
    x=dict(stages=[],attempts=0,classes=[],bins=0,zero_prefix=False,plan=(),proved_contact=False)
    if timing:return PLAIN(None,s.packet,a,b,bank,mode,x)
    try:
        y,w=scatter.run(m.op,s.packet,a,b,bank,mode,x)
        upper=ceiling(s,x)
        need(m.credits<=upper<=ck.CAP,('reserve',s.n,x['bins'],x['plan'],m.credits,upper))
    except Stop:
        y,w='HOLD',()
        x['stages']=[]
        upper=ck.CAP
    need(m.credits<=cap and m.width<=1023 and m.mul_width<=511 and x['attempts']<=2,'price')
    need((y=='YES'and len(w)==4)or(y in ('HOLD','IMPOSSIBLE')and not w),'evidence')
    ambiguity=int(x['stages'][-1][-1]) if y=='YES'and x['stages'] and not x['proved_contact']else 0
    return dict(decision=y,words=w,uncertain=ambiguity,credits=m.credits,visits=1 if x['zero_prefix']else(s.used+511)//512,
        public_reads=bank.size,loads=bank.count,width=m.width,mult=m.mul_width,denied=m.denied,
        units=dict(m.units),reserve=upper,**x)
