"""Post-study signed, shifted branch controls. No changes to any draw or reader."""
from pathlib import Path
from collections import Counter
import sys,json,runpy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pair,sparse as r,sweep as t
from sweep import atlas,b,need,reader,s,digest,l
v=runpy.run_path(str(HERE/'verify.py'))
def shear(rows,c):
    out=[(x,c,*v)for x,y,*v in rows]
    m=Counter(x for x,y,*w in out if not any(w))
    u,z=sorted(x for x,n in m.items()if n>=2)[:2]
    first=[i for i,t in enumerate(out)if t[0]==u and not any(t[2:])][:2]
    last=[i for i,t in enumerate(out)if t[0]==z and not any(t[2:])][:2]
    # At (1,1), both rows with the same former x have the same dot product.
    # At (1,0), the two left and two right corners cancel across the two layers.
    for i,side,up,sign in zip(first+last,(2,9,2,9),(0,0,z-u,z-u),(1,-1,-1,1),strict=True):
        out[i]=(u-side,c+side+up,*(sign*w for w in (128,-127,53,9)))
    need(all(-128<=x<=128 for row in out for x in row),'domain')
    return tuple(out)
def check():
    out=[];buf=l.r.make();wrong=0
    for name,fam,unscaled in pair.generate():
        if name[-1]!='1':continue
        for offset in (-113,-1,1,83):
            rows=shear(unscaled,offset);q=(1,1)
            lhs=Counter();rhs=Counter()
            for dataset,f,body in [(rows,lambda x,y:x+y-offset,lhs),(unscaled,lambda x,y:x,rhs)]:
                for x,y,*vs in dataset:
                    for k,w in enumerate([1]+vs):body[f(x,y),k]+=w
            need(lhs==rhs,'translated sums')
            tree,m=l.build(rows,buf);rt,x=r.extend(rows,buf,tree,m)
            base,_=b.build(rows,b.make())
            known=v['layout'](rows,base,rt,x['switched'])
            need(x['switched'] and len(known[1])==4,'four exceptions')
            ov=b.read(base,b.make(),q);prev=l.read(tree,buf,q);ev=r.read(rt,buf,q)
            d=v['verify'](rows,q,base,rt,known,ov,prev,ev)
            need(d==offset and ev['outcome']==('YES'if fam=='lower'else'IMPOSSIBLE'),'signed shift or direction')
            need(r.read(rt,buf,q,ev['credits'])==ev,'cap')
            denied=r.read(rt,buf,q,ev['credits']-1)
            need(denied['denied'] and not denied['words'],'insufficient credits')
            for k in [15472,15656,15840,15841,15844,15871]:
                tmp=bytearray(rt);tmp[k]^=1
                try:v['layout'](rows,base,bytes(tmp),1)
                except ValueError:wrong+=1
                else:raise ValueError('missed mutation')
            out.append(dict(control=name,query=q,delta=d,mode=m['kind'],before=prev['outcome'],result=ev['outcome'],
                         credits=ev['credits'],visits=ev['visits'],words=ev['words'],raw=digest(reader.pack(rows)),
                         store=digest(rt),event=digest(s.dump(ev).encode())))
    need(len(out)==8 and wrong==48,'coverage')
    print(json.dumps(dict(result='PASS',checks=out,mutations_rejected=wrong),sort_keys=True,indent=2))
if __name__=='__main__':check()
