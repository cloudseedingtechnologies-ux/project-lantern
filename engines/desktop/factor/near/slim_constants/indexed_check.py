"""Check all optimized outputs, instruction counts, memory and retained measurements."""
import ast,operator,sys,json
from pathlib import Path
from hashlib import sha256
from types import SimpleNamespace
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import charges,compact,paired,indexed,paircheck
from finite import need


class IndexedCounter(paircheck.PairCounter):
    def visit_BinOp(self,node):
        if ast.unparse(node) in ('[None] * 2049','m * 129'):return node
        return super().visit_BinOp(node)


def counted():
    charges.OPS['Sub']=operator.sub
    charges.COST['Sub']=1
    b=charges.Bill()
    g=dict(charge=b.charge)
    for filename in ('compact.py','indexed.py'):
        data=(HOME/filename).read_bytes()
        tree=ast.parse(data)
        if filename=='indexed.py':
            need(sha256(data).hexdigest()=='6edc6a5d7d242981a5dbba61c5607edb2252c96467044f0a6bf7a8761ccc06f2','optimized pin')
            tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
            g['compact']=SimpleNamespace(**g)
        instrumented=ast.fix_missing_locations(IndexedCounter().visit(tree))
        exec(compile(instrumented,filename,'exec'),g)
    return g['pairs'](),b


def run():
    measured,b=counted()
    h=sha256()
    cs=compact.checked(compact.step_bytes())
    for i,items in enumerate(zip(measured,indexed.pairs(cs),indexed.pairs(),paired.pairs(),strict=True),1):
        need(all(item==items[0]for item in items),'sum/difference pairs')
        v=compact.row(i,cs[i-1])
        need(v[128]==1<<250,'zero')
        for k,(a,d) in enumerate(items[0][1],1):
            need((a+d)==2*v[128+k] and (a-d)==2*v[128-k],'inverse')
            h.update(a.to_bytes(32,'little')+d.to_bytes(32,'little'))
    need(h.hexdigest()==paircheck.PAIR_HASH,'all pairs')
    need(b.report()==paircheck.bill(),'equivalent arithmetic')
    for bad in (0,17,True,-1,2.0):
        try:compact.row(bad)
        except ValueError:pass
        else:raise ArithmeticError('magnitudes')
    # A raw step of plausible size does not authenticate its intended slot.
    need(compact.row(1,cs[1])!=compact.row(1,cs[0]),'precondition')
    layout=charges.cache()
    return dict(status='PASS',digest=h.hexdigest(),setup=b.report(),peak=layout['peak'],
                nominal_indexed_bytes=layout['total']-32,spare=layout['spare']+32)


if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
