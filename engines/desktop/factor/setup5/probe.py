"""Read-only AST observer for the pinned ordinary-setup extensions only."""
import ast, operator
from types import SimpleNamespace

OPS=dict(Add=operator.add, Sub=operator.sub, Mult=operator.mul, FloorDiv=operator.floordiv,
         BitAnd=operator.and_, LShift=operator.lshift, RShift=operator.rshift,
         abs=abs, max=max, bit_length=int.bit_length,
         Lt=operator.lt, LtE=operator.le, Gt=operator.gt, Eq=operator.eq, NotEq=operator.ne)

def charge(op,*a):
    return ast.Call(ast.Name('apply',ast.Load()),[ast.Constant(op),*a],[])

def truth(a):
    return charge('NotEq',a,ast.Constant(0))

class Observe(ast.NodeTransformer):
    def visit_Subscript(self,n):
        # Indexing is structural, including sign traversal.
        return n
    def visit_BinOp(self,n):
        if isinstance(n.left,ast.List):return n
        return charge(type(n.op).__name__,self.visit(n.left),self.visit(n.right))
    def visit_AugAssign(self,n):
        # Optional diagnostic counters do not drive the algorithm.
        if ast.unparse(n.target).startswith('counts['):return n
        assert isinstance(n.target,ast.Subscript)
        left=ast.Subscript(n.target.value,n.target.slice,ast.Load())
        return ast.Assign([n.target],charge(type(n.op).__name__,left,self.visit(n.value)))
    def visit_Compare(self,n):
        if isinstance(n.ops[0],ast.Is) or ast.unparse(n.left)=='mode':return n
        args=[n.left]+n.comparators
        assert len(n.ops)==1 or ast.unparse(n)=='0 < t < 1 << 134'
        ops=[charge(type(o).__name__,self.visit(a),self.visit(b))
             for o,a,b in zip(n.ops,args[:-1],args[1:],strict=True)]
        return ast.BoolOp(ast.And(),ops)if len(ops)>1 else ops[0]
    def visit_If(self,n):
        # Charge scalar truth tests. Index i and the mode of operation are structural.
        raw=ast.unparse(n.test)
        n=self.generic_visit(n)
        if raw in ('v[0]','t'):n.test=truth(n.test)
        return n
    def visit_comprehension(self,n):
        assert not n.ifs or [ast.unparse(v)for v in n.ifs]==['v[0]']
        n=self.generic_visit(n)
        n.ifs=[truth(x)for x in n.ifs]
        return n
    def visit_BoolOp(self,n):
        first=ast.unparse(n.values[0])
        n=self.generic_visit(n)
        if first=='mask >> j & 1':n.values[0]=truth(n.values[0])
        return n
    def visit_Call(self,n):
        if isinstance(n.func,ast.Attribute) and n.func.attr=='bit_length':
            return charge('bit_length',self.visit(n.func.value))
        if isinstance(n.func,ast.Name)and n.func.id in ('max','abs'):
            if ast.unparse(n)=='max(map(abs, xs))':
                return ast.Call(ast.Name('peak',ast.Load()),[ast.Name('xs',ast.Load())],[])
            return charge(n.func.id,*map(self.visit,n.args))
        return self.generic_visit(n)

def compile_helpers(side,zero,prices):
    book=[0,0,0,0] # price, wide operations, maximum multiplier width, maximum result width
    def apply(k,*args):
        m=max(v.bit_length()for v in args)
        if k=='Mult':
            assert m<=511
            book[2]=max(book[2],m)
        wide=m>511 or (k=='Mult' and sum(v.bit_length()for v in args)>511)
        book[0]+=prices.get(k,prices['Compare'])+2*wide
        book[1]+=int(wide)
        result=OPS[k](*args)
        book[3]=max(book[3],result.bit_length())
        assert book[3]<=1023
        return result
    def peak(xs):
        a,b,c,d=(apply('abs',x)for x in xs)
        return apply('max',apply('max',a,b),apply('max',c,d))
    def compile_part(source,names,env):
        mod=ast.parse(source)
        mod.body=[x for x in mod.body if isinstance(x,ast.FunctionDef)and x.name in names]
        assert len(mod.body)==len(names)
        tree=Observe().visit(mod)
        exec(compile(ast.fix_missing_locations(tree),'observed_setup','exec'),env)
        return env
    s=compile_part(side,{'_contact','_upper','_same','_fields'},
                   dict(relay=SimpleNamespace(_HALF=(1<<328)-1),apply=apply))
    z=compile_part(zero,{'_correct'},dict(side=SimpleNamespace(_upper=s['_upper']),apply=apply,peak=peak))
    def run(g,inc,orientation,d,nums,mask):
        # 36 low-field credits were already paid by the Factor base.
        book[:]=[-36,0,0,0]
        sc=[0]*7
        fields=s['_fields'](g,d,nums,inc,orientation,'full',sc)
        before=tuple(fields)
        side_stats=tuple(book)
        book[:]=[0,0,0,0]
        zc=[0]*6
        final=z['_correct'](g,inc,orientation,d,nums,fields,mask,zc)
        return (before,side_stats,tuple(sc)),(tuple(final),tuple(book),tuple(zc))
    return run
