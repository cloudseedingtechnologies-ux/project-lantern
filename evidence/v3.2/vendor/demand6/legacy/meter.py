"""A counted numerical instruction model. Counts only numeric.py functions, also for dense."""
import ast,operator,types,math
from pathlib import Path
from packed import need

PRICE={'Add':1,'Sub':1,'USub':1,'Mult':2,'FloorDiv':8,'RShift':1,'LShift':1,
       'BitAnd':1,'abs':1,'min':1,'max':1,'bit_length':1,'Compare':1,
       'isqrt':64,'rom':4,'wide':2}
OPS={'Add':operator.add,'Sub':operator.sub,'Mult':operator.mul,'FloorDiv':operator.floordiv,
     'LShift':operator.lshift,'RShift':operator.rshift,'BitAnd':operator.and_,
     'USub':operator.neg,'abs':abs,'min':min,'max':max,'bit_length':int.bit_length,'isqrt':math.isqrt,
     'Eq':operator.eq,'NotEq':operator.ne,'Lt':operator.lt,'Gt':operator.gt,'LtE':operator.le,'GtE':operator.ge,'Is':operator.is_}
class Halt(Exception):pass
class Instrument(ast.NodeTransformer):
    def emit(self,s,xs):
        need(s in OPS,'unknown op '+s)
        return ast.Call(ast.Name('charge',ast.Load()),[ast.Constant(s),*xs],[])
    def visit_BinOp(self,n):return self.emit(type(n.op).__name__,[self.visit(n.left),self.visit(n.right)])
    def visit_UnaryOp(self,n):return self.emit(type(n.op).__name__,[self.visit(n.operand)])
    def visit_Compare(self,n):
        need(len(n.ops)==1,'chained comparison')
        return self.emit(type(n.ops[0]).__name__,[self.visit(n.left),self.visit(n.comparators[0])])
    def visit_AugAssign(self,n):raise ValueError('use explicit additions')
    def visit_Call(self,n):
        if isinstance(n.func,ast.Attribute):
            if n.func.attr=='append':return self.generic_visit(n)
            need(n.func.attr=='bit_length','method')
            return self.emit(n.func.attr,[self.visit(n.func.value)])
        if isinstance(n.func,ast.Name) and n.func.id in OPS:
            need(not n.keywords,'keyword')
            return self.emit(n.func.id,[self.visit(t) for t in n.args])
        return self.generic_visit(n)
def compile_kernels():
    p=Path(__file__).with_name('numeric.py')
    tree=ast.parse(p.read_text())
    for i,n in enumerate(tree.body):
        if isinstance(n,ast.FunctionDef):tree.body[i]=Instrument().visit(n)
    return compile(ast.fix_missing_locations(tree),'numeric.py','exec')
KERNELS=compile_kernels()
class Meter:
    def __init__(self,cap,table):
        self.cap=cap;self.rom_bytes=table;self.cost=0;self.t={k:0 for k in PRICE}
        self.denied=None
        self.fn=types.ModuleType('counted')
        self.fn.charge=self.op
        exec(KERNELS,self.fn.__dict__)
    def tick(self,key):
        if self.cost+PRICE[key]>self.cap:
            self.denied=key
            raise Halt()
        self.cost+=PRICE[key];self.t[key]+=1
    def op(self,s,*xs):
        self.tick(s if s in PRICE else 'Compare')
        # A 1024-bit add, comparison, or a wide result costs an additional 2 units.
        if any(x is not None and x.bit_length()>511 for x in xs) or (s=='Mult' and xs[0].bit_length()+xs[1].bit_length()>511):
            self.tick('wide')
        y=OPS[s](*xs)
        if y.bit_length()>1023:raise OverflowError()
        return y
    def fetch(self,t):
        self.tick('rom')
        if not -2048<=t<=2048:raise ValueError('ROM')
        i=(2048+t)*17
        return int.from_bytes(self.rom_bytes[i:i+17],'little')
def table():
    # Taylor through 80. Absolute analytic error < 1 in Q160 at all supported inputs.
    S=1<<160;out=bytearray()
    for t in range(-2048,2049):
        l=h=S
        if t:
            for j in range(80,0,-1):
                a,b=(l,h) if t>0 else (h,l)
                d=j*512
                l=S+a*t//d;h=S-((-b*t)//d)
            l-=1;h+=1
        need(l>>32==h>>32,'ambiguous exponential')
        out.extend((l>>32).to_bytes(17,'little'))
    return bytes(out)
