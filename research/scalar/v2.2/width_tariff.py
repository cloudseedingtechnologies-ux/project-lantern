"""Independent sensitivity check for the A and A2 three-way maximum only.
Invoke from any directory with the path to the frozen kit as the first argument.
No kit files changed. No rescoring or formula substitution besides the tariff.
"""
from pathlib import Path
import ast,csv,io,json,lzma,sys
from collections import Counter
from hashlib import sha256
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
import draw,meter
from packed import wire,build,need,digest
from pilot import read

# Rewrite max(a,b,c) to max(a,max(b,c)) before applying the original AST meter.
# Preserve scalar argument evaluation order and short-circuiting.
class Split(ast.NodeTransformer):
    count=0
    def visit_Call(self,node):
        x=self.generic_visit(node)
        if isinstance(x.func,ast.Name) and x.func.id in ('min','max') and len(x.args)!=2:
            need(x.func.id=='max' and len(x.args)==3 and not x.keywords,'new n-ary call')
            self.count+=1
            x.args=[x.args[0],ast.Call(ast.Name('max',ast.Load()),x.args[1:],[])]
        return x

frozen=json.loads((root/'freeze.json').read_bytes())
for f,h in frozen.items():
    need(digest((root/f).read_bytes())==h,'freeze '+f)
drawlock=json.loads((root/'draw.json').read_bytes())
need(digest((root/'freeze.json').read_bytes())==drawlock['freeze'],'draw')
tree=ast.parse((root/'numeric.py').read_text())
t=Split()
tree=t.visit(tree)
need(t.count==1,'wrong change count')
for i,n in enumerate(tree.body):
    if isinstance(n,ast.FunctionDef):
        tree.body[i]=meter.Instrument().visit(n)
meter.KERNELS=compile(ast.fix_missing_locations(tree),'in_memory_numeric.py','exec')
methods=('A','A2')
def run():
    old={}
    with lzma.open(root/'trial'/'trace.jsonl.xz','rt') as f:
        for line in f:
            x=json.loads(line)
            key=x['stream'],x['q'],x['method']
            if key[2] in methods:
                need(key not in old,'duplicate')
                old[key]=x
    summary={}
    for a in methods:
        summary[a]=dict(n=0,yes=0,original=0,corrected=0,delta=0,increased=0,decreased=0,unchanged=0,
                        changed_denied=0,changed_decision=[],changed_schedule=[],changed_numerical_trace=[])
    rom=meter.table()
    for name,family,m,rows,qs in draw.streams(drawlock['seed']):
        raw=wire(rows)
        for a in methods:
            tree=build(raw,a,m)
            s=summary[a]
            for q in qs:
                source=old.pop((name,q,a))
                need(source['raw']==digest(raw) and source['tree']==digest(tree) and source['m']==m,'physical binding')
                v=source['event']
                y=json.loads(json.dumps(read(rom,raw,q,a,m,tree)))
                pair=[name,q]
                s['n']+=1
                s['yes']+=int(y['status']=='YES')
                s['original']+=v['credits']
                s['corrected']+=y['credits']
                delta=y['credits']-v['credits']
                s['delta']+=delta
                s['increased' if delta>0 else 'decreased' if delta<0 else 'unchanged']+=1
                s['changed_denied']+=int(y['denied']!=v['denied'])
                if any(y[k]!=v[k] for k in ('status','words')):
                    s['changed_decision'].append(pair)
                if any(y[k]!=v[k] for k in ('reason','visits','opens','attempts')):
                    s['changed_schedule'].append(pair)
                def numeric(t):
                    return [[x[k]for k in ('action','node','box','words','ok')]for x in t]
                if numeric(v['trace'])!=numeric(y['trace']):
                    s['changed_numerical_trace'].append(pair)
    need(not old and all(s['n']==384 for s in summary.values()),'incomplete')
    return summary

if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
