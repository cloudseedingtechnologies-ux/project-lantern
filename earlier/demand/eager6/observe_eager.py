"""Independent AST tariff cross-check of the EagerReuse ordinary path."""
import ast,csv,json,lzma,sys
from pathlib import Path
from types import SimpleNamespace
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
from qualify import need,sha,PARENT,OTHER
def main(parent,new,kit,prior):
    need(__debug__,'assertions')
    need(sha((prior/'probe.py').read_bytes())=='68e752cc2a1633858a59ed5a77d92a098a42e2a0bc5e4b3b45ba5a1139749c54','probe')
    sys.path[1:1]=[str(kit),str(prior)]
    import probe,relay,compact,eager
    class Extra(probe.Observe):
        def visit_Call(self,n):
            if ast.unparse(n)=='max(map(abs, fields))':
                return ast.Call(ast.Name('peak',ast.Load()),[ast.Name('fields',ast.Load())],[])
            return super().visit_Call(n)
    fee=wide=mul=result=0
    def apply(kind,*v):
        nonlocal fee,wide,mul,result
        a=max(x.bit_length()for x in v)
        large=a>511
        if kind=='Mult':
            mul=max(mul,a)
            large=large or sum(x.bit_length()for x in v)>511
        wide+=large
        fee+=2*large+(2 if kind=='Mult'else 8 if kind=='FloorDiv'else 1)
        y=probe.OPS[kind](*v)
        result=max(result,y.bit_length())
        return y
    def peak(xs):
        a,b,c,d=[apply('abs',x)for x in xs]
        return apply('max',apply('max',a,b),apply('max',c,d))
    def helper(f,names,**env):
        tree=ast.parse(f.read_bytes())
        tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in names]
        need(len(tree.body)==len(names),'helpers')
        env.update(peak=peak,relay=relay,apply=apply)
        exec(compile(ast.fix_missing_locations(Extra().visit(tree)),'observed','exec'),env)
        return SimpleNamespace(**env)
    sides=helper(kit/'side.py',('_upper','_same','_contact'))
    candidate=helper(H/'eager.py',('_constant','_ordinary'),side=sides)
    with (H/'retrospective.csv').open(newline='')as f:
        recorded={(r['tag'],r['name'],r['raw']):r for r in csv.DictReader(f)}
    roll=0
    scans=0
    streams=0
    for tag in [*PARENT,*OTHER]:
        source=parent/('ad'+PARENT[tag])if tag in PARENT else new/('ad'+tag)
        items=json.loads((source/'streams.json').read_bytes())
        with lzma.open(source/'streams.xz')as raws,lzma.open(new/('w'+tag)/'packets.xz')as packets:
            for item in items:
                fee=0
                streams+=1
                raw=raws.read(20480)
                pkt=packets.read(15872)
                record=recorded.pop((tag,item['name'],sha(raw)))
                need(sha(pkt)==record['packet'],'packet')
                mask=int(record['mask'])
                if mask!=15:
                    g=relay._group(raw)
                    flags=[-1]*4
                    pairs=list(relay._pair(g))
                    base=tuple(x<<251 for x in g[128])
                    for m,step in enumerate(eager._STEPS,1):
                        values=relay._both(compact.row(m,step),pairs,base)
                        for orient,(d,num)in zip((-1,1),values):
                            offset=(m-1)*512+256*(orient>0)
                            if pkt[offset+1]:continue
                            measured=candidate._ordinary(g,d,num,step,orient,mask,flags)
                            fields=[int.from_bytes(pkt[offset+i:offset+i+63],'little',signed=True)for i in (2,65,128,191)]
                            need(fields==measured,'fields')
                            scans+=1
                need(fee==sum(int(record[k])for k in ('ordinary','midpoint','signed')),'cost',tag,item['name'],fee)
                roll+=fee
    need(not recorded and mul<=351 and result<=991,'scope')
    print(json.dumps(dict(status='PASS',streams=streams,ordinary_addresses=scans,charged=roll,
                         max_multiplier=mul,max_result=result,wide=wide),sort_keys=True))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
