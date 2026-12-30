"""Post-hoc root check. The producer is reused to obtain bytes, then raw coefficients
are checked with binomial inversion, exact integer powers and nearest remainders."""
from pathlib import Path
from math import comb
import csv,json,sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from compare import wire,build,digest,need,inputs
import local
def verify(t,rows):
    need(len(t)==31*512 and not any(t[500:512]),'padding')
    agg=[[0]*257 for _ in range(5)]
    for k,*v in rows:
        for i,x in enumerate([1]+v):agg[i][k+128]+=x
    for i,col in enumerate(agg):
        buf=t[100*i:100*i+100]
        if not any(col):
            need(buf==bytes([255])+bytes(99),'zero');continue
        p,a=buf[:2];need(p<=13 and a<=30,'fields')
        kernel=[(-1)**i*comb(p,i) for i in range(1,p+1)]
        for j in range(257):
            col[j]-=sum(w*col[j-i] for i,w in enumerate(kernel,1) if j>=i)
        need(not p or not any(col[-p:]),'leftover')
        need(2**a>=sum(map(abs,col)) and 2**a<2*sum(map(abs,col)),'scale')
        pts=[(j-128,t)for j,t in enumerate(col)if t]
        l=pts[0][0];u=pts[-1][0]
        h=int.from_bytes(buf[97:99],'little',signed=True)
        b=buf[99]
        need(0<=l+u-2*h<=1 and b<=7,'center')
        rad=max(1,u-h,h-l)
        need(2**b>=rad and 2**b<2*rad,'radius')
        for r in range(19):
            den=1<<(a+7*r)
            v=int.from_bytes(buf[2+5*r:7+5*r],'little',signed=True)
            num=sum(t*(k-h)**r for k,t in pts)<<38
            need(-den<=2*(num-v*den)<den,'quantization')
def root(rows,m):
    raw=wire(rows);data=local.seal(build(raw,m)[0],13)
    verify(data,rows)
    return digest(raw),digest(data)
with (B/'local.csv').open()as f:rec=list(csv.DictReader(f))
ix={(r['panel'],r['name'],int(r['q'])):(r['raw'],r['tree']) for r in rec}
need(len(ix)==len(rec)==1664,'indexed')
for panel,name,fam,m,rows,qs in inputs(json.loads((B/'draw24.json').read_bytes())['seed']):
    identity=root(rows,m)
    for q in qs:need(ix.pop((panel,name,q))==identity,'binding')
need(not ix,'missing')
with (B/'translation.csv').open()as f:rec=list(csv.DictReader(f))
ix={(int(r['k']),int(r['q'])):r['raw']for r in rec}
need(len(ix)==len(rec)==512,'shift count')
for q in (-16,16):
    u,v=(65,-63)if q>0 else (-63,65)
    for k in range(-128,128):
        rows=[(k,u,0,0,0),(k+1,v,0,0,0)]+[(0,0,0,0,0)]*2046
        need(ix.pop((k,q))==root(rows,7)[0],'sweep binding')
print(json.dumps(dict(root_checks=928,regression_bindings=1664,sweep_bindings=512,fields_checked=5*928,status='PASS'),sort_keys=True))
