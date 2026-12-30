"""Post-hoc independent precision sensitivity. Scope restricted to 384 seen requests.
The binary working scale is a detail of this oracle. No implication is made for
Horizon fixed-width F values, setup credits, or runtime resource costs.
"""
from pathlib import Path
from collections import Counter, defaultdict
import sys, csv, json, lzma
sys.path.insert(0,str(Path(__file__).resolve().parent))
import referee as R
def main(root,output):
    base=Path(root)
    wires=lzma.decompress((base/'records/fbreakwater/wires.xz').read_bytes())
    wp={R.sha(raw):R.unpack(raw) for raw in [wires[i:i+20480] for i in range(0,len(wires),20480)]}
    rows=list(csv.DictReader((base/'controls/panel15.csv').open()))
    scales=(160,192,224,256,320,348,384,448,512,640,768,816,1024,1280)
    counts=defaultdict(Counter)
    out=[]
    for r in rows:
        bank=R.grouped(wp[r['wire']],int(r['a']),int(r['b']))
        item={k:r[k] for k in ('id','index','wire','family','a','b','harbor_y','truth')}
        for p in scales:
            d,N=R.boxes(bank,p)
            words=R.nearest(d,N,bank)
            verdict='unproved words'
            if words is not None:
                R.check(R.textwords(words)==r['nearest'],"inconsistent words")
                valid=R.certify(d,N,words)
                verdict='unproved error'
                if valid is not None:
                    R.check(valid[0]==r['truth'],"inconsistent error")
                    verdict='both'
            counts[p][verdict]+=1
            item[p]=verdict
            if verdict=='both' and 'first' not in item:item['first']=p
        out.append(item)
    with Path(output).open('x') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(out)
    print('first:',sorted(Counter(r['first']for r in out).items()))
    print('held:',sorted(Counter((r['truth'],r['first']) for r in out if r['harbor_y']=='HOLD').items()))
    print('family:',sorted(Counter((r['family'],r['first']) for r in out).items()))
    print('combined:', sorted((p,c['both']) for p,c in counts.items()))
if __name__=='__main__':main(*sys.argv[1:])
