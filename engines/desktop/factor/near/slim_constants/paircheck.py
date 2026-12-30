"""Direct pair layout, width and signed moment checks."""
import sys,ast,json
from pathlib import Path
from hashlib import sha256
from types import SimpleNamespace
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import paired,compact,finite,charges,benchmark
from finite import need,product,narrow

PAIR_HASH='5f84139fd2eb06b678c2b52c5fda0b343f68d9b93b260a991bc1955a0b6779ef'


class PairCounter(charges.InstructionCounter):
    def visit_FunctionDef(self,node):
        if node.name=='pairs':return self.generic_visit(node)
        return super().visit_FunctionDef(node)


def bill():
    charges.OPS['Sub']=__import__('operator').sub
    charges.COST['Sub']=1
    b=charges.Bill()
    ns=dict(charge=b.charge)
    core=ast.parse((HOME/'compact.py').read_bytes())
    tree=ast.fix_missing_locations(PairCounter().visit(core))
    exec(compile(tree,'core','exec'),ns)
    ns['compact']=SimpleNamespace(**ns)
    data=(HOME/'paired.py').read_bytes()
    need(sha256(data).hexdigest()=='c6a0afc8422afc51c961e722ce99a88672eb3e4428ef946c6eb8fb2f332f7559','pair source')
    tree=ast.parse(data)
    tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
    instr=ast.fix_missing_locations(PairCounter().visit(tree))
    exec(compile(instr,'pair','exec'),ns)
    for a,z in zip(ns['pairs'](),paired.pairs(),strict=True):need(a==z,'instrumentation')
    report=b.report()
    need(report['credits']==18727,'pair credits')
    return report


def raw():
    # Two legal streams. One has no mass at key zero and many empty keys.
    for sparse in (False,True):
        ticks=[[0]*5 for _ in range(257)]
        for i in range(2048):
            k=(i*67+21)%257
            if sparse:k=2*(k%64)+1
            g=ticks[k]
            g[0]+=1
            for j in range(1,5):
                g[j]+=(i*47*j+11*k+j)%257-128
        yield ticks


def high(x,y,h):
    a,b=divmod(x,1<<h)
    c,d=divmod(y,1<<h)
    cross=product(a,d)+product(b,c)+(product(b,d)>>h)
    return narrow((product(a,c)<<h)+cross)>>(656-h)


def all_powers(steps):
    h=sha256()
    maximum=0
    for p in steps:
        v=t=1<<656
        for j in range(257):
            if j:
                v=high(v,p,320)
                t=high(t,p,328)
            need(t==v and 1<<656<=v<1<<668,'Q656 progression')
            maximum=max(maximum,v.bit_length())
            h.update(v.to_bytes(84,'little'))
    return dict(digest=h.hexdigest(),maximum_bits=maximum,values=16*257)


def main():
    source=benchmark.paired_bytes()
    steps=compact.checked(source[65280:66608])
    # Reversing or misordering a valid table must fail whole-table validation.
    for data in (source[:1328],source[65280:66607],source[65280:66609]):
        try:compact.checked(data)
        except ValueError:pass
        else:raise ArithmeticError('bad payload')
    for k in range(1328):
        altered=bytearray(source[65280:66608])
        altered[k]^=1<<(k%8)
        try:compact.checked(altered)
        except ValueError:pass
        else:raise ArithmeticError('corruption')
    pool=list(raw())
    checks=0
    h=sha256()
    direct=compact.rows(steps,shared=False)
    for legacy,actual,signed in zip(benchmark.legacy(source,True),paired.pairs(steps),direct,strict=True):
        need(legacy==actual and signed[0]==actual[0],'layout')
        v=signed[1]
        pairs=actual[1]
        for x,y in pairs:h.update(x.to_bytes(32,'little')+y.to_bytes(32,'little'))
        for rows in pool:
            for k in range(5):
                positive=negative=rows[128][k]<<251
                for j,(u,w) in enumerate(pairs,1):
                    p,n=rows[128+j][k],rows[128-j][k]
                    even=product(u,p+n)
                    odd=product(w,p-n)
                    positive=narrow(positive+even+odd)
                    negative=narrow(negative+even-odd)
                for lhs,weights in ((positive,v),(negative,reversed(v))):
                    rhs=narrow(sum(product(row[k],x) for row,x in zip(rows,weights,strict=True))<<1)
                    need(lhs==rhs,'paired sealed moment')
                    checks+=1
    need(h.hexdigest()==PAIR_HASH,'hash')
    return dict(status='PASS',sha256=h.hexdigest(),rejected=1331,moments=checks,
                setup=bill(),Q656=all_powers(steps))


if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
