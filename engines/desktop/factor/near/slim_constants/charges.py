"""Count candidate arithmetic on executed operands using the fixed scalar tariff."""
from collections import Counter
import ast,sys,json,operator
from pathlib import Path
from hashlib import sha256
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from finite import H_PINS, need
import compact

COST=dict(Add=1, Mult=2, FloorDiv=8, RShift=1, LShift=1, BitAnd=1, wide=2)
OPS=dict(Add=operator.add,Mult=operator.mul,FloorDiv=operator.floordiv,
         RShift=operator.rshift,LShift=operator.lshift,BitAnd=operator.and_)


class Bill:
    def __init__(self):
        self.n=Counter()
        self.l=self.r=self.value=0
    def charge(self,k,a,b):
        l,r=a.bit_length(),b.bit_length()
        if k=='Mult':
            self.l=max(self.l,l)
            self.r=max(self.r,r)
            need(max(l,r)<=511,'wide multiply input')
        self.n[k]+=1
        if max(l,r)>511 or (k=='Mult' and l+r>511):self.n['wide']+=1
        z=OPS[k](a,b)
        self.value=max(self.value,z.bit_length())
        need(z.bit_length()<=1023,'wide result')
        return z
    def report(self):
        return dict(counts=self.n,credits=sum(COST[k]*n for k,n in self.n.items()),
                    max_operand_bits=[self.l,self.r],max_output_bits=self.value)


class InstructionCounter(ast.NodeTransformer):
    """Observe numerical arithmetic in compact.py without charging structural indices."""
    def visit_Module(self,node):
        node.body=[self.visit(x)if isinstance(x,ast.FunctionDef)else x for x in node.body]
        return node

    def visit_FunctionDef(self,node):
        if node.name not in ('_seed','_ladder','steps','_bases','_direct','_shared'):
            return node
        return self.generic_visit(node)

    def visit_BinOp(self,node):
        source=ast.unparse(node)
        if source in ('[_ONE] * 257','m * k','128 + k','128 - k'):
            return node
        name=type(node.op).__name__
        need(name in OPS,source)
        return ast.Call(ast.Name('charge',ast.Load()),[ast.Constant(name),self.visit(node.left),self.visit(node.right)],[])


def run():
    source=(HOME/'compact.py').read_bytes()
    need(sha256(source).hexdigest()=='cf9b39d7ec2a4af9d8dd0d9cc0088d628529357e48a848dba5113e8fdebdb2b9','source')
    tree=ast.fix_missing_locations(InstructionCounter().visit(ast.parse(source)))
    env={}
    exec(compile(tree,'counted setup','exec'),env)
    ledger={}
    m=Bill()
    env['charge']=m.charge
    seq=env['steps']()
    need(seq==compact.steps(),'high')
    ledger['all_steps']=m.report()
    for mode in ('direct','shared'):
        m=Bill()
        env['charge']=m.charge
        h=sha256()
        for i,z in env['rows'](seq,shared=mode=='shared'):
            for x in z:h.update(x.to_bytes(32,'little'))
        need(h.hexdigest()==H_PINS['grid'],mode)
        ledger[mode]=m.report()
        ledger[mode]['with_steps']=ledger[mode]['credits']+ledger['all_steps']['credits']
        ledger[mode]['with_steps_and_paired_sums']=ledger[mode]['with_steps']+4096
    need([ledger[k]['credits']for k in ('all_steps','direct','shared')]==[1309,32768,15506],'tariff')
    return ledger


def cache():
    # Check last-use metadata and maximum live capacity down to individual slots.
    last=compact._last()
    counts=Counter(m*k for m in range(1,17)for k in range(1,129))
    active=set()
    hits=peak=0
    highpoints=[]
    for m in range(1,17):
        local=0
        for k in range(1,129):
            g=m*k
            if g in active:hits+=1
            counts[g]-=1
            if counts[g]:
                active.add(g)
                need(last[g]>m,'premature expiry')
            else:
                active.discard(g)
                need(last[g]==m,'late expiry')
            local=max(local,len(active))
        highpoints.append(local)
        peak=max(local,peak)
    need(peak==303 and hits==1092 and not active,'overlap')
    # Combined direct addressing entry has bits for a last-use magnitude and
    # a slot. Free-list pointers reside in unoccupied slots.
    shape=dict(retained_Q274_and_Q250=peak*(35+35+32+32),index_and_expiry=2*2049,
               one_signed_row=257*32,all_steps=1328,wide_slots=12*128,
               grouped_keys=257*14,all_Q250_moments=32*5*35)
    need(sum(shape.values())<=65536,'logical allocation')
    return dict(peak=peak,hits=hits,distinct=len(counts),per_row_max=highpoints,
                bytes=shape,total=sum(shape.values()),spare=65536-sum(shape.values()))


if __name__=='__main__':print(json.dumps(dict(setup=run(),cache=cache()),sort_keys=True,indent=2))
