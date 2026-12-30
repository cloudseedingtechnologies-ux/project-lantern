"""Independent development ablation. Recenter Summit strip profiles and
embed them along diagonals while preserving the marked score projection.
This is synthetic evaluation data. No generator inputs enter preparation.
"""
from pathlib import Path
from collections import Counter
import sys,lzma,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from controls import tide,ck,need,sha,tag,fmt,slant,direct,measure,dumps,seam

def challenge(key,w):
    normal=(key==15)
    base=ck.old.unpack(w)
    if len({r[0]for r in base})>8:
        base=[(y,x,*v)for x,y,*v in base]
    xs=sorted({r[0]for r in base})
    low={x:min(r[1]for r in base if r[0]==x)for x in xs}
    for t in (1,-1):
        for a in (-7,7):
            for b in (1,-1):
                counts=Counter()
                raw=[];reference=[]
                for x,y,*vals in base:
                    # Even column weights and integer shifts. No rounding.
                    i=counts[x,y];counts[x,y]+=1
                    l=xs.index(x)
                    u=30*l-45 if normal else 16*l-64
                    z=y-low[x]-64
                    reference.append((u,z,*vals))
                    if normal and i>=2:
                        # Four-count sites become two two-count sites whose
                        # scores are identical at this particular address.
                        u+=1;z-=a*b
                    raw.append((u+t*z,z,*vals))
                query=(a,b-t*a)
                need(max(abs(x)for r in raw for x in r)<=128 and
                     1<=sum(map(abs,query))<=16,'range')
                g=direct.project(raw,query)
                need(g==direct.project(reference,(a,b)),'projection changed')
                yield raw,query,(a,b,t),len(g)

def main(src):
    a=src/'fsky'
    need(sha((a/'receipt.json').read_bytes())=='917ed8405148f0156bf53fb4f963402a08e528741b6e3cfe1c99053a5fc48b0d'
        and sha((a/'wires.xz').read_bytes())==json.loads((a/'receipt.json').read_bytes())['files']['wires.xz'],'source')
    raw=lzma.decompress((a/'wires.xz').read_bytes())
    for key in (15,19):
        for rows,q,oldaddr,P in challenge(key,raw[20480*key:20480*(key+1)]):
            ref=direct.truth(rows,q);nearest=ref['words']
            wire=ck.old.pack(rows);h=measure.taylor.Original(measure.independent.pack(wire))
            ref2=h.check(*q,None)
            need(nearest==tuple(ref2['nearest'])and ref['gate']=='YES','truth')
            results={}
            for engine in ('Shore','Ripple'):
                pair=[]
                for lib in (seam,tide):
                    p,ev=lib.build(wire,1,engine)
                    need(p.route==engine and p.state.n==1024 and p.state.light>8,'oblique')
                    a0=lib.ask(p,*q)
                    item=measure.assess(a0,dict(id=key,q=q),ref2,nearest)
                    cuts=measure.probe(a0,lambda k:lib.ask(p,*q,k))
                    need(p.setup>=ev['supplement']and ev['supplement']<=1400000,'limit')
                    if lib is tide:
                        sw,r,proof=slant.decode(p.state)
                        need(proof and r==-oldaddr[-1] and not sw,'basis sensing')
                    pair.append({**item,'bill':p.setup,'extra_read':p.reads,'packet':p.state.digest,'cuts':cuts,
                                 'plan':a0['plan'],'fixes':a0.get('stripe',()),'trace':tag(a0)})
                results[engine]=pair
            print(dumps(dict(source=key,raw=sha(wire),q=q,coords=oldaddr,bins=P,nearest=fmt(nearest),
                             measured=results)),flush=True)
if __name__=='__main__':main(Path(sys.argv[1]))
