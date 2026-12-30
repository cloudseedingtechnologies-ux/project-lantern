"""Bind the one-tick pairs back to physical rows, score addresses and directed Taylor boxes."""
from pathlib import Path
from collections import Counter
import csv,hashlib,io,json,lzma,runpy,subprocess,sys
root=Path(__file__).resolve().parents[1]
def require(b,m):
    if not b:raise ValueError(m)
def dec(raw):
    for j in range(2048):
        k=int.from_bytes(raw[7*j:7*j+7],'little')
        yield tuple(((k>>(9*i))&511)-128 for i in range(6))
def main(folder):
    seed=bytes.fromhex(json.loads((root/'harbor15/draw.json').read_bytes())['breakwater'])
    g=runpy.run_path(str(root/'breakwater_blind/deliver/generate.py'))
    out=subprocess.check_output([sys.executable,'-IBS',str(root/'delivery10/independent.py'),str(folder)])
    tests={}
    for z in csv.DictReader(io.StringIO(out.decode())):
        key=z['id'],int(z['a']),int(z['b'])
        require(key not in tests,'address')
        tests[key]=z
    panel={}
    with lzma.open(folder/'wires.xz') as w:
        for name,family,wire,qs,meta in g['_draw'](seed):
            require(w.read(20480)==wire,'regenerated physical rows')
            for q in qs:
                dst=tests[name,*q]
                require(dst['raw']==hashlib.sha256(wire).hexdigest(),'identity')
            panel[meta[0]]=name,family,list(dec(wire)),qs
        require(not w.read() and len(panel)==24 and len(tests)==384,'coverage')
    pairs=[]
    for i in (0,2):
        la,fa,left,lq=panel[i];ra,fb,right,rq=panel[i+1]
        require(lq==rq,'paired addresses')
        delta=Counter(tuple(b-a for a,b in zip(l,r,strict=True))for l,r in zip(left,right,strict=True))
        require(len(delta)==2 and delta.pop((0,)*6)==1024,'unchanged subset')
        shift,n=delta.popitem()
        require(n==1024 and sum(map(abs,shift[:2]))==1 and not any(shift[2:]),'unit subset')
        flips=[];same=0
        for q in lq:
            a,b=tests[la,*q],tests[ra,*q]
            same+=int(a['nearest']==b['nearest'])
            if a['truth']==b['truth']:continue
            def bounds(z):
                low,high=int(z['lo_minus_tenth']),int(z['hi_minus_tenth'])
                require(low<=high and (high<0 if z['truth']=='POSSIBLE' else low>0),'strict separation')
                return dict(id=z['id'],verdict=z['truth'],words=z['nearest'],gap=[low,high])
            flips.append(dict(q=q,left=bounds(a),right=bounds(b),same_words=a['nearest']==b['nearest']))
        pairs.append(dict(ids=[la,ra],family=[fa,fb],moved=n,delta_xy=shift[:2],
                  identical_nearest_at=same,queries=len(lq),flips=flips))
    print(json.dumps(dict(unit='signed difference of nearest relative error from 1/10, times 10^210',
               pairs=pairs,verdict_flips=sum(len(p['flips'])for p in pairs),
               flips_with_identical_words=sum(z['same_words'] for p in pairs for z in p['flips'])),sort_keys=True,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
