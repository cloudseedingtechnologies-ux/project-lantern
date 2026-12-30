"""Tide. Directed proofs on independent cases, cross-check the stored transition code."""
from pathlib import Path
import sys,json,lzma,runpy,hashlib
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import tide,attest,seam
from tide import S,ck,need,sha,tidesign as ts,slant,crest
from assay import dumps,tag,fmt
import stripe_oracle as direct
import measure
def address():
    # Pinned independent fixture maker. It reads and verifies its own source inventory.
    peer=runpy.run_path(str(D.parent/'crest_audit/audit.py'))
    for j,(degree,copies) in enumerate(((2,False),(3,False),(2,True),(3,True))):
        alt=peer['fixture']('x',0,degree=degree,duplicate=copies)
        data=[]
        for x,y,z in peer['ck'].decode(alt.packet):
            for i in range(z[0]):
                data.append((x,y,*(k//z[0]+int(i<k%z[0])for k in z[1:])))
        raw=ck.old.pack(data);s=ck.make(raw)
        need(alt.digest==s.digest,'physical')
        ev,notes=S.prepare(s)
        prev,a=crest.extra(s,ev,notes)
        new,b=ts.extra(s,ev,notes)
        cnt,p=attest.verify(raw,new)
        need(p==(4 if copies else 1)and cnt==32*p,'claims')
        if degree==2:need(a['plus']==0,'unreported four cuts')
        if degree==3:need(a['plus']==1,'unreported missing copies')
        need(ts.extra(s,ev,notes,b['total'])==(new,b),'paid')
        low,part=ts.extra(s,ev,notes,b['total']-1)
        need(part['status']=='spent'and part['plus']<b['plus'],'premature')
        attest.verify(raw,low)
        need(ts.extra(s,ev,notes,ev.fee)[0]==ev.seal,'zero')
        control=tide.make(raw,32)
        need(control.state==new,'packet')
        passed=0
        for i in [*range(-16,0),*range(1,17)]:
            sig=direct.truth(data,(i,0))
            z=tide.ask(control,i,0)
            need(z['decision']==sig['gate']and
                 (z['decision']!='YES'or z['words']==sig['words']),'physical')
            measure.probe(z,lambda cap:tide.ask(control,i,0,cap));passed+=1
        print(dumps(dict(kind='start',id=j,d=degree,copies=copies,raw=sha(raw),new=b,old=a,
                         old_packet=prev.digest,issued=p,signs=cnt,cap_tests=passed)),flush=True)
def extremes():
    for u,v in [(1,0),(1,-1),(15,-1)]:
        pts=[(-128,128,(1024,-131072,131072,0,0)),(128,-128,(1024,131072,-131072,0,0))]
        m=crest.Meter(20000000)
        n,items,anchors,lanes=ts.collect(m.op,pts,u,v,range(4))
        grid=ts.table(m,items)
        k=0
        for r,ans in grid(n,lanes,16//(u+abs(v))):
            s=1 if r>0 else -1;need(ans=={0:s,1:-s},'sign')
            k+=1
        print(dumps(dict(kind='width',ray=[u,v],span=n[1]-n[0],tests=k,mult=m.mul_width,width=m.width,fee=m.credits)))
def variants():
    with lzma.open(D.parent/'work/fsky/wires.xz')as w:
        for j in range(24):
            raw=w.read(20480)
            if j not in (18,22):continue
            rows=ck.old.unpack(raw)
            if len({v[1]for v in rows})<len({v[0]for v in rows}):
                rows=[(y,x,*v)for x,y,*v in rows]
            xs=sorted({v[0]for v in rows})
            for mirror in (1,-1):
                # Embed a compact family on a pair of diagonals. No reader receives the basis.
                g=[(mirror*y+xs.index(x)-len(xs)//2,y,*v)for x,y,*v in rows]
                yield j,mirror,g,ck.old.pack(g)
def angled():
    for j,mirror,rows,raw in variants():
        queries=[(a,b-mirror*a)for a in range(-15,16)for b in (-1,1)if abs(a)+abs(b-mirror*a)<=16]
        refs=[direct.truth(rows,q)for q in queries]
        for eng in ('Shore','Ripple'):
            z,rec=tide.build(raw,len(queries),eng)
            w=seam.make(raw,len(queries),eng)
            need(min(len({t[l]for t in rows})for l in (0,1))>8 and z.route==eng and rec['stripe']['status']=='ready','shape')
            sw,p,table=slant.decode(z.state)
            need(not sw and p==-mirror,'basis')
            count=Counter()
            details=[]
            for q,oracle in zip(queries,refs,strict=True):
                new=tide.ask(z,*q);old=seam.ask(w,*q)
                need(old['decision']==new['decision']==oracle['gate'],'decision')
                measure.probe(new,lambda cap:tide.ask(z,*q,cap))
                k=oracle['words']
                count[new['decision']]+=1
                if new['words']:
                    for key,o in [('old',old),('new',new)]:
                        dif=sum((1<<i)for i,(x,y)in enumerate(zip(k,o['words'],strict=True))if x!=y)
                        need(not dif&~o['uncertain'],'proof')
                        count[key+'_proved']+=not bool(o['uncertain'])
                        count[key+'_off']+=bool(dif)
                        v=direct.project(rows,q);bounds=direct.ranges(v)
                        need(len(v)>0 and measure.numeric(o['words'])==measure.numeric(k),'unexpected numeric mismatch')
                    count['changed']+=old['words']!=new['words']
                details.append([q,oracle['gate'],fmt(k),fmt(old['words']),old['uncertain'],fmt(new['words']),
                    new['uncertain'],new['credits'],new.get('stripe')])
            print(dumps(dict(kind='angled',source=j,engine=eng,raw=sha(raw),mirror=mirror,table=rec['stripe'],
                 summary=count,calls=details)),flush=True)
if __name__=='__main__':address();extremes();angled()
