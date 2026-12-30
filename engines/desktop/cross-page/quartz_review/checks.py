"""Synthetic compatibility tests, using a private Atlas arithmetic mock."""
import ast,sys,json
from collections import Counter
from copy import deepcopy
from decimal import Decimal,localcontext
from hashlib import sha256
from math import comb
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import audit as A
B=run_path(str(ROOT/'atlas/bench.py'))
need=A.need
# Replace only the address base and two constants in the private mock.
env=B['read'].__globals__
env['PREFIX']=0
program=ast.parse((ROOT/'atlas/kernel.py').read_text())
for node in program.body:
    if isinstance(node,ast.Assign):
        name=node.targets[0].id
        if name in ('MASS_ERR','VALUE_ERR'):
            n=2048 if name=='MASS_ERR' else 262144
            node.value=ast.Constant((n*56)*2**110+1)
    if isinstance(node,ast.FunctionDef):
        B['_METER'].Instrument().visit(node)
env['_KERNEL']=compile(ast.fix_missing_locations(program),'mock_kernel','exec')

def mock_rom():
    data=bytearray()
    for a in range(-16,17):
        for b in range(-16,17):
            i=B['QUERY_INDEX'].get((a,b))
            data.extend(bytes(2)if i is None else bytes([i//18+1,i%18]))
    for a,entries in B['_PLAN']:
        for b,i,r in entries:data.extend(bytes([16+b,r]))
    alphabet=sorted({a*x for a in range(17)for x in range(-128,129)})
    table={t:B['_floor'](t)>>110 for t in alphabet}
    rank={k:i for i,k in enumerate(table)}
    for t in range(-2048,2049):data.extend(rank.get(t,65535).to_bytes(2,'little'))
    for f in table.values():data.extend(f.to_bytes(30,'little'))
    return bytes(data).ljust(69649,b'\x00'),table

def one(rows,q,table):
    # Explicit two-pass contraction with original packing and witness logic.
    a,b=q
    columns={}
    for x,y,*vals in rows:
        group=columns.setdefault(y,[0]*5)
        for j,c in enumerate((1,*vals)):group[j]+=table[a*x]*c
    d,*z=[sum(v[j]*table[b*y] for y,v in columns.items())//(1<<124)for j in range(5)]
    payload=B['_record'](d,z,B['_witness'](rows,q))
    tree=bytearray(15872)
    at=B['_address'](B['ALL'].index(q))
    tree[at:at+28]=payload
    return bytes(tree),at

def diff(n,k):
    rows=[]
    for j in range(n+1):
        z=comb(n,j)*k*(-1)**j
        while z:
            v=max(-128,min(128,z))
            rows.append((j,0,v,-v,v,-v))
            z-=v
    return rows

def boundary():
    # Keep the numerator fixed while redistributing the zero-value rows.
    with localcontext() as ctx:
        ctx.prec=90
        e=lambda x:(Decimal(x)/512).exp()
        rows=diff(13,4)
        desired=Decimal('1.1')*4*(e(1)-1)**13*(1<<126)
        count=Counter()
        moves=[]
        for order in (1,2,3,4):
            for stride in (1,2,4,8):
                edits={60+stride*k:comb(order,k)*(-1)**(order-k)for k in range(order+1)}
                gain=sum(e(k)*v for k,v in edits.items())
                for k,v in edits.items():count[k]+=16*max(0,-v)
                moves.append((gain,edits))
        n=2048-len(rows)-sum(count.values())
        left=desired-sum(e(r[0])for r in rows)-sum(e(k)*v for k,v in count.items())
        tick=max(i for i in range(-128,128) if e(i)*n<=left)
        count[tick]+=n
        gap=left-e(tick)*n
        delta=e(tick+1)-e(tick)
        coarse=int(gap/delta)
        count[tick]-=coarse
        count[tick+1]+=coarse
        gap-=delta*coarse
        for gain,edits in sorted(moves,reverse=True,key=lambda v:v[0]):
            use=min(16,int(gap/gain))
            for k,v in edits.items():count[k]+=use*v
            gap-=gain*use
        need(0<=gap<Decimal('2e-10') and min(count.values())>=0,'boundary synthesis')
        rows.extend((t,0,0,0,0,0) for t,n in count.items() for _ in range(n))
        return tuple(rows)

def pad(rows):
    return tuple(rows)+((0,0,0,0,0,0),)*(2048-len(rows))

def corrupt(buf,pos):
    return buf[:pos]+bytes([buf[pos]^1])+buf[pos+1:]

def reject(fn,*args):
    try:fn(*args)
    except ValueError:return 1
    raise AssertionError('missed mutation')

def run():
    buf,table=mock_rom()
    weights=A.verify_rom(buf)
    need(all(weights[t+2048]==f for t,f in table.items()),'direct table')
    altered=sum(reject(A.verify_rom,corrupt(buf,j))for j in (0,2178,3266,11460,68849,69648))
    fixtures=[
        ('empty',pad([]),(1,0)),
        ('projection',((0,0,1,2,3,4),(5,7,-1,2,-3,-4))*1024,(7,-5)),
        ('extreme',((128,128,-128,128,127,-127),)*2048,(16,0)),
        ('minimum',((128,128,1,-1,1,-1),)*2048,(-16,0)),
        ('dense',tuple((i%257-128,(11*i)%257-128,(13*i)%251-123,
                          (29*i)%255-128,0,i%97-43)for i in range(2048)),(5,11)),
        ('strict',pad(diff(13,3)),(1,0)),
        ('tiny',pad(diff(14,1)),(1,0)),
        ('near',pad(diff(13,4)),(1,0)),
        ('edge',boundary(),(1,0))]
    summary={}
    for label,rows,q in fixtures:
        tree,at=one(rows,q,table)
        event=B['read'](tree,buf,q)
        need(A.verify(rows,q,weights,tree,event),'matched native event')
        summary[label]=[event['outcome'],event['credits'],event['visits'][0],tree[at+27]&15]
        if label in ('strict','projection'):
            for j in [0,5,10,15,20,25,26,27]:
                altered+=reject(A.verify,rows,q,weights,corrupt(tree,at+j),event)
            for k in ('words','visits','credits','units','negative','reason','status','outcome','trace'):
                bad=deepcopy(event)
                bad[k]='changed'
                altered+=reject(A.verify,rows,q,weights,tree,bad)
    need({v[0]for v in summary.values()}=={'YES','IMPOSSIBLE','HOLD'},'all three verdicts')
    return dict(rom_sha256=sha256(buf).hexdigest(),axis_ticks=len(table),cases=summary,
                mutations_rejected=altered,inputs={f:sha256((ROOT/f).read_bytes()).hexdigest()
                    for f in ('atlas/bench.py','atlas/kernel.py','plane_math/audit.py',
                              'plane_truth/oracle.py','referee/truth.py')})
if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
