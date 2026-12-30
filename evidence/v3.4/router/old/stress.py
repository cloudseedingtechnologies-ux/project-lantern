"""Separate post-primary challenge. Never used for tuning. Original readers are intact."""
from pathlib import Path
import sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
import regulated,score,draw,json
from packed import digest,need
def streams(seed):
    for j in range(12):
        m=6+j%2
        qs=draw.queries(j)
        def gen(tag,d,mode='plain'):
            rng=draw.Draw(seed,j,'stress-'+tag)
            start=rng.below(17-d)
            rows=[]
            for i in range(1024):
                dirty=start<=i//64<start+d
                k=draw.grid_key(rng,m)
                if dirty:k+=rng.sign()*(4+rng.below(12))
                if mode=='edge':
                    k=(-1 if (j//2)%2 else 1)*(16*m+rng.sign())
                v=tuple(rng.near(119) for _ in range(4))
                u=[-t for t in v]
                if mode=='edge':
                    # A small exact mean on two neighboring integer keys
                    u[0]+=2
                elif mode!='zero' and i==0:
                    u[0]+=1+(j%3)
                rows.extend([(k,*v),(k,*u)])
            return rows
        def item(group,rows):
            return f'{group}_{j:02}',group,m,rows,qs
        def disperse(rows):
            return [rows[128*(t%16)+8*p+t//16] for p in range(16) for t in range(128)]
        yield item('three',gen('three',3))
        yield item('all',gen('all',16))
        yield item('zero',gen('zero',1,'zero'))
        for d,x,y in ((1,'one','one_spread'),(2,'two','two_spread')):
            rows=gen(x,d)
            yield item(x,rows)
            yield item(y,disperse(rows))
        yield item('edge',gen('edge',0,'edge'))
if __name__=='__main__':
    f=B/'stress_freeze.json'
    lock=json.loads((B/'stress_draw.json').read_text())
    need(lock['freeze']==digest(f.read_bytes()),'freeze')
    spec=json.loads(f.read_text())
    need(all(digest((B/k).read_bytes())==v for k,v in spec.items()),'sealed')
    need(score.snapshot()==json.loads((B/'freeze.json').read_text()),'original sources')
    draw.streams=streams
    score.run(lock['seed'],Path(sys.argv[1]))
