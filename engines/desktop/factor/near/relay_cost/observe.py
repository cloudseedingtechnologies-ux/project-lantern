"""Read-only observation of a pinned relay in an isolated test namespace."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import ast,operator,sys,struct,math,types
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import cost


def need(x,m):
    if not x:raise ArithmeticError(m)


def sources():
    items={}
    for line in (H/'inputs.sha256').read_text().splitlines():
        h,p=line.split('  ',1)
        f=H/p
        need(f.resolve().is_relative_to(H.parents[1]) and not f.is_symlink(),p)
        data=f.read_bytes()
        need(sha256(data).hexdigest()==h,p)
        items[f.name]=data
    need(len(items)==8,'source count')
    return items


def node(name,*args):
    return ast.Call(ast.Name(name,ast.Load()),list(args),[])


class Setup(ast.NodeTransformer):
    def visit_FunctionDef(self,n):
        self.name=n.name
        return self.generic_visit(n)

    def visit_Assign(self,n):
        if ast.unparse(n.targets[0]) in ('off','j'):return n
        return self.generic_visit(n)

    def visit_Subscript(self,n):
        # List, packet and key addressing, including direction, is structural.
        return n

    def visit_BinOp(self,n):
        if isinstance(n.left,ast.List):return n
        return node('observe',ast.Constant(type(n.op).__name__),self.visit(n.left),self.visit(n.right))

    def visit_AugAssign(self,n):
        dest=deepcopy(n.target)
        dest.ctx=ast.Load()
        return ast.Assign([n.target],node('observe',ast.Constant(type(n.op).__name__),dest,self.visit(n.value)))

    def visit_Compare(self,n):
        if any(isinstance(o,(ast.Is,ast.IsNot))for o in n.ops):return n
        if isinstance(n.left,ast.Call)and ast.unparse(n.left.func)=='len':return n
        args=[n.left]+n.comparators
        tests=[node('observe',ast.Constant(type(o).__name__),self.visit(a),self.visit(b))
               for o,a,b in zip(n.ops,args[:-1],args[1:],strict=True)]
        return ast.BoolOp(ast.And(),tests)if len(tests)>1 else tests[0]

    def visit_BoolOp(self,n):
        if self.name=='_pair':
            return ast.BoolOp(n.op,[node('truth',v)for v in n.values])
        return self.generic_visit(n)

    def visit_UnaryOp(self,n):
        if isinstance(n.op,ast.Not)and isinstance(n.operand,ast.Call)and ast.unparse(n.operand.func)=='any':
            return node('observe',ast.Constant('Eq'),self.visit(n.operand),ast.Constant(False))
        return self.generic_visit(n)

    def visit_If(self,n):
        if self.name=='_precise' and ast.unparse(n.test)=='m':
            n.test=node('truth',n.test)
        return self.generic_visit(n)

    def visit_Call(self,n):
        if isinstance(n.func,ast.Attribute)and n.func.attr=='bit_length':
            return node('observe',ast.Constant('bit_length'),n.func.value)
        if isinstance(n.func,ast.Name):
            if n.func.id=='max':
                need(ast.unparse(n)=='max(map(abs, num))','max')
                return node('calc_peak',ast.Name('num',ast.Load()))
            if n.func.id in ('sum','any'):
                return node('record_'+n.func.id,self.visit(n.args[0]))
        return self.generic_visit(n)


def functions(src,choose,env,transform=None):
    tree=ast.parse(src)
    tree.body=[n for n in tree.body if choose(n)]
    if transform is not None:tree=transform().visit(tree)
    exec(compile(ast.fix_missing_locations(tree),'pinned_subset','exec'),env)


def setup(data):
    def observe(k,*xs):
        nonlocal maxprod,maxwidth
        m=max(x.bit_length()for x in xs)
        total[k if k in cost.PRICE else 'Compare']+=1
        if k=='Mult':
            maxprod=max(maxprod,m)
            need(m<=511,'multiply')
        if m>511 or (k=='Mult' and sum(x.bit_length()for x in xs)>511):total['wide']+=1
        y=ops[k](*xs)
        maxwidth=max(maxwidth,y.bit_length())
        need(maxwidth<=1023,'overflow')
        return y
    def truth(x):return observe('NotEq',x,0)
    def peak(xs):
        a,b,c,d=map(abs,xs)
        total['abs']+=4
        return observe('max',observe('max',a,b),observe('max',c,d))
    def record_sum(items):
        t=0
        for x in items:t=observe('Add',t,x)
        return t
    def record_any(items):
        return any(truth(v)for v in items)
    ops=dict(Add=operator.add,Sub=operator.sub,Mult=operator.mul,FloorDiv=operator.floordiv,
             BitAnd=operator.and_,LShift=operator.lshift,RShift=operator.rshift,bit_length=int.bit_length,
             Lt=operator.lt,LtE=operator.le,Eq=operator.eq,NotEq=operator.ne,max=max)
    shared=dict(observe=observe,record_sum=record_sum,record_any=record_any,truth=truth,calc_peak=peak)
    upstream=dict(shared)
    def assignments(n):return isinstance(n,ast.Assign)
    def accepted(n):
        return isinstance(n,ast.FunctionDef)and n.name in ('_seed','steps','_ladder','row','_direct','_bases')
    functions(data['compact.py'],assignments,upstream)
    functions(data['compact.py'],accepted,upstream,Setup)
    env=dict(shared,struct=struct,compact=SimpleNamespace(**upstream))
    functions(data['relay.py'],assignments,env)
    functions(data['relay.py'],lambda n:isinstance(n,ast.FunctionDef),env,Setup)
    total=Counter()
    maxprod=maxwidth=0
    def run(raw):
        nonlocal maxwidth,maxprod
        total.clear()
        maxprod=maxwidth=0
        packet=env['_seal'](raw)
        return packet,dict(total),maxprod,maxwidth
    return run


def fixed_query(data):
    # Load the actual corrected meter definitions without challenge runners,
    # file-loaded comparator code or the external meter's optional kernel table.
    env=dict(ast=ast,operator=operator,math=math,types=types,need=need)
    def chosen(n):
        return (isinstance(n,ast.Assign)and ast.unparse(n.targets[0])in ('PRICE','OPS')
                or isinstance(n,ast.ClassDef)and n.name in ('Halt','Instrument','Meter'))
    functions(data['meter.py'],chosen,env)
    need(env['PRICE']==cost.PRICE,'tariff')
    env['old']=env['Meter'].op
    functions(data['regulated.py'],lambda n:isinstance(n,ast.FunctionDef)and n.name=='arity',env)
    env['Meter'].op=env['arity']
    env['KERNELS']=compile('','empty','exec')
    def compile_gate(source):
        t=ast.parse(source)
        for i,n in enumerate(t.body):
            if isinstance(n,ast.FunctionDef):t.body[i]=env['Instrument']().visit(n)
        return compile(ast.fix_missing_locations(t),'pinned_gate','exec')
    f=dict(SHORT=compile_gate(data['kernels.py']),CODE=compile_gate(data['arithmetic.py']),
           meter=SimpleNamespace(**env),need=need)
    functions(data['factor.py'],lambda n:isinstance(n,ast.FunctionDef)and n.name in ('gate','read'),f)
    return SimpleNamespace(**f)


def portable(data):
    # Running only the exact pinned in-memory copies in their own module globals.
    for name in ('compact','kernels','arithmetic','relay'):
        mod=types.ModuleType(name)
        sys.modules[name]=mod
        exec(compile(data[name+'.py'],name+'.py','exec'),mod.__dict__)
    return mod
