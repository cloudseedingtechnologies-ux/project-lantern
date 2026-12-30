"""Two independently designed 96-entry threshold pairs, a tuned tangent
and one matched control where collinearity cannot be certified by key.
"""
from pathlib import Path
from math import comb
from collections import Counter
import sys,runpy
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import collision,guard
from collision import h,store,prism,prices,visit,sha,need,V,B
RG=runpy.run_path(str(ROOT/'rayguard_review/verify.py'))
TAY=runpy.run_path(str(ROOT/'direction_challenge/verify.py'))
def stronger(counts):
    poly=Counter()
    for dx,factor in ((0,7),(-90,-2),(90,-2)):
        for i in range(18):
            for j in range(4):
                poly[i+j-10+dx]+=factor*(-1)**(17-i)*comb(17,i)*comb(3,j)
    out=[]
    for x,w in sorted(poly.items()):
        while w:
            v=max(-128,min(128,w));out.append((x,0,v,0,0,0));w-=v
    need(len(out)==1690,'stronger active')
    for i,n in enumerate(counts,26):
        for t in (i,-i):out.extend([(t,0,0,0,0,0)]*n)
    need(len(out)==2048,'profile')
    return tuple(out)
def tangent():
    a=runpy.run_path(str(ROOT/'direction_challenge/calibrate.py'))
    recipe=a['tune'](256,(8*a['mass'](256)*4//3)>>126,245,256)
    profile=[0]*256
    for m,u,v,j in recipe:
        p=a['stencil'](256,abs(m),u,v,j)
        for i,x in enumerate(p):profile[i]+=x if m>0 else -x
    need(max(map(abs,profile))<=256,'values')
    # Individual physical tuples need not be collinear. Exactly grouped
    # four-vectors are. This stresses the distinction between both rules.
    rows=tuple((i-128,0,*((x*d*(k+1))//8-(x*d*k)//8 for d in (1,2,2,4)))
               for i,x in enumerate(profile)for k in range(8))
    return rows,recipe
def examples():
    for name,rows in collision.generate():yield 'original'+name,rows,4
    yield 'tightA',stronger((35,17,59,68)),4
    yield 'tightB',stronger((30,32,44,73)),4
    rows,_=tangent()
    yield 'touch',rows,1
    # Re-express the same sums on two y planes. Every x projection is
    # unchanged. Neither plane alone lies in the previous 1D span.
    rt=[]
    for i in range(256):
        x=sum(w[2]for w in rows[8*i:8*i+8])
        for y in (-1,1):
            d=(int(y<0),1,1,2)
            for j in range(4):
                rt.append((i-128,y,*((x*u*(j+1))//4-(x*u*j)//4 for u in d)))
    yield 'split',tuple(rt),1
def verify_guard(ref,packet,buf,q,boxes,d,base,cuts):
    vote=guard.read(packet,buf,q)
    guard.independent(boxes[q],vote,base,d,RG)
    h.C['clean']('RayGuard',ref,vote)
    typekey=(base['outcome'],vote['outcome'],d is not None,vote['attempts'])
    if typekey not in cuts:
        bill=vote['credits']
        need(vote==guard.read(packet,buf,q,bill),'guard limit')
        for cap in [0,bill-1]:
            m=guard.read(packet,buf,q,cap)
            need(m['denied']and not m['words']and m['outcome']=='HOLD'and m['credits']<=cap,'negative limit')
        cuts.add(typekey)
    return vote
def main(out):
    out.mkdir(mode=0o700)
    core=h.b.make();buf=store.make()
    ans={};wires={};cuts=set();profile={};Gcuts=set()
    with (out/'votes.jsonl').open('xb')as g:
        for name,rows,a in examples():
            z,m=h.b.build(rows,core)
            pk,stats,charges,boxes=h.setup(rows,z,buf,m['credits'])
            ex,meta=guard.add(rows,pk['Prism'],stats['Prism']['tails'])
            verify,d=RG['layout'](rows,z,ex,buf)
            need(verify==boxes['Prism'] and d==meta['direction'],'direction')
            wires[name]=dict(physical=h.reader.pack(rows),Quartz=z,**pk,RayGuard=ex)
            for k,v in wires[name].items():
                with (out/(name+'-'+k+'.bin')).open('xb')as f:f.write(v)
            budget=Counter();status=Counter();target=Counter()
            for q in store.Q:
                ref=h.s.oracle.reference(rows,q)
                old=h.b.read(z,core,q)
                need(h.qa['verify'](rows,q,h.qa['verify_rom'](core),z,old),'quartz')
                votes=h.assess(q,ref,buf,pk,boxes,cuts)
                new=verify_guard(ref,ex,buf,q,verify,d,votes['Prism'],Gcuts)
                votes.update(Quartz=old,RayGuard=new)
                selected=abs(q[0])==a and (name!='split'or q[1]==0)
                for k,v in votes.items():
                    budget[k]+=v['credits'];status[k+'_'+v['outcome']]+=1
                    if selected:target[k+'_'+v['outcome']]+=1
                if selected:
                    low,high,near=TAY['check'](rows,q)
                    need((low>0)==(ref.feasibility=='IMPOSSIBLE') and
                         near==tuple(h.C['unit'](w)for w in ref.closest),'Taylor')
                    delta=(low,high,TAY['PRINT'])
                else:delta=None
                h.lines(g,dict(name=name,q=q,status=ref.feasibility,nearest=ref.closest,
                               margin=delta,events=votes))
                if q==(a,0):
                    profile[name]=dict(status=ref.feasibility,nearest=ref.closest,delta=delta,proof=new)
            ans[name]=dict(totals=status,targets=target,bills=budget,build=stats,guard=meta,charges=charges,
                       records={k:sha(u)for k,u in wires[name].items()})
            print(name,status['Halo_HOLD'],status['Prism_HOLD'],status['RayGuard_HOLD'],d,flush=True)
    diff={}
    for row in ('original','tight'):
        A,B=[wires[row+v]for v in 'AB']
        diff[row]={k:sum(x!=y for x,y in zip(A[k],B[k],strict=True))for k in A}
        need(A['Halo']==B['Halo']and A['Prism']!=B['Prism']and A['physical']!=B['physical'],'pair mismatch')
        for letter,outcome in [('A','YES'),('B','IMPOSSIBLE')]:
            v=ans[row+letter]['targets']
            need(v['Prism_'+outcome]==v['Quartz_'+outcome]==v['Halo_HOLD']==50,'cliff')
    ans0=ans['touch']['targets']
    need(ans0['Prism_HOLD']==ans0['RayGuard_IMPOSSIBLE']==62,'tangent')
    need(ans['split']['targets']['RayGuard_HOLD']==2,'absence')
    h.put(out/'result.json',dict(status='PASS',data=ans,examples=profile,unequal_bytes=diff,
         stencils=tangent()[1],cuts=sorted(Gcuts),vote_digest=sha((out/'votes.jsonl').read_bytes())))
if __name__=='__main__':
    need(sys.flags.isolated and sys.flags.no_site and __debug__,'use -IBS')
    main(Path(sys.argv[1]))
