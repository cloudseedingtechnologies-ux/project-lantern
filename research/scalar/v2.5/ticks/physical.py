"""Post-hoc 12th-order orthogonal, radial, equality and tie probes.
Run with the hash-verified Desktop Seven Bins base directory as argument.
"""
from pathlib import Path
import runpy,hashlib,sys,json
from math import comb
from collections import Counter
def require(condition):
    if not condition:raise ArithmeticError('physical control failed')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
H=Path(__file__).resolve().parent
base=Path(sys.argv[1]).resolve()
manifest=base/'SHA256SUMS'
require(sha(manifest)=='31835e96eb9ed44f665c82953f0bfaf1b3e7837d137623029978fdcd5166ed8d')
require(all(not (base/r[66:]).is_symlink() and sha(base/r[66:])==r[:64] for r in manifest.read_text().splitlines()))
r=runpy.run_path(str(base/'post/all_ticks.py'))
ref=r['ref'];stream=r['trial'].stream;center=r['centered']
rom=(base/'scripts/series.bin').read_bytes()
require(rom==center.provision())
def signed(i):return i if i>=0 else 32768-i
def probes():
    z=[(1+i%4)*(-1)**(i//4)for i in range(64)]
    u=[q for i in range(0,64,2)for q in [z[i+1],-z[i]]]
    require(sum(i*j for i,j in zip(z,u))==0)
    for name,v,want in [('orthogonal',u,'NO'),('radial',z,'YES'),('equality',[0]*64,'YES')]:
        rows=[]
        for j in range(7):
            c=(-1)**j*comb(6,j)
            words=[signed(10*a+c*b) for a,b in zip(z,v)]
            rows.extend([[-144,j,words,1],[-144,j,[0]*64,10]])
        yield name,rows,list(map(signed,z)),want
    odds=[7]*26+[9]*6+[11]*16+[13]*16
    require(sum(t*t for t in odds)==6400)
    sign=[(-1)**i for i in range(64)]
    words=[signed(a*b)for a,b in zip(odds,sign)]
    final=[signed((a//2+(a//2%2))*b)for a,b in zip(odds,sign)]
    yield 'ties',[[-144,j,w,1]for j in range(7)for w in (words,[0]*64)],final,'YES'
data=json.loads((H/'panel.json').read_bytes())
ticks=sorted(v*x[0]for x in data['certificates']for v in (-1,1))
require(len(set(ticks))==898)
for T,a,k,*_ in data['certificates']:
    require(center.route(T)==(a,k) and center.route(-T)==(a,k))
sets={}
for label,values in [('new',ticks),('outside',[-173,173])]:
    scores=Counter()
    h=hashlib.sha256()
    for kind,rows,words,want in probes():
        b=ref.make_bank(rows)
        require(stream.build(rows)==b)
        for t in values:
            a,k=center.route(t)
            require(center.ORDERS[(6*a).bit_length()]==min(168,2*(820//(6*a).bit_length())))
            vote=center.decide(b,t,rom)
            q=ref.solve(b,t)
            require(vote[3] and list(vote[0])==words==q['words'] and vote[1]==want)
            require(q['feasible']==(want=='YES')and q['equality']==(kind in ('ties','equality')))
            require(len(q['proof']['ties'])==(64 if kind=='ties' else 0))
            scores[want]+=1;scores[kind]+=1
            h.update(json.dumps([kind,t,rows,vote],sort_keys=True,separators=(',',':')).encode()+b'\n')
    sets[label]=dict(scores=scores,ticks=len(values),records=4*len(values),sha256=h.hexdigest())
print(json.dumps(sets,sort_keys=True))
