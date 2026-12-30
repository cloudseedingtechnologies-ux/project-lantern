"""Check finite address bounds, error margins and every deliberately changed delivery."""
import sys,json
from pathlib import Path
from itertools import product
from fractions import Fraction as R
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exercise as e

def caps():
    states=page=length=0
    for m,x,y in product(range(16),range(17),range(17)):
        if m==15 and x+y:continue
        states+=1
        stride=(18*(4-m.bit_count())+7)//8
        offset=3
        used=set()
        for n in (x,y):
            size=4+(16-n)*stride+252*bool(n)
            assert size<=(391 if n else 148)
            length=max(length,size)
            for j in range(1,n):
                pos=(offset+(j-1)//2,252*((j-1)%2))
                assert pos not in used and pos[1]+252<=512
                used.add(pos)
                page=max(page,pos[0])
            offset+=n//2
        assert offset<=19 and {k for k,_ in used}==set(range(3,offset))
    assert (states,page,length)==(4336,18,391)
    cost=282+21
    seal=257*6*4+257*2*43+128*11*4+32*5*36+128*128+8192
    query=2*512+128*128+8192+1024
    assert seal==64238 and query==26624
    assert max(seal,query)<=65536
    assert 69649+15872+20480+65536+128==171665
    assert 1700*(1<<498)+198 < 1<<509
    assert 4*(1<<509)**2==1<<1020
    assert 2**228*2**275==2**503
    assert R(12,124)<R(1,10) and R(10,508)<R(1,10)
    d=R(4,1<<102)
    assert (1+R(16,256)+d)/(16-d)<R(1,10)
    eps=[R(1,2048),R(33,256),R(1023,1024)/(1-R(1023,2**480)),R(1,2)]
    assert max(eps)<1-R(1,2048)
    assert (1-max(eps))*R(1,1<<408)-R(2,1<<498)>R(1,1<<420)
    assert 9*R(1,1<<420)>11*R(4,1<<498)
    return dict(states=states,max_record=page,max_root=length,seal_plan=seal,query_plan=query,
                max_sign_credits=cost,max_duplex_credits=282)

def run():
    changes=[]
    for name,raw in e.cases():
        if not name.startswith('mid_'):continue
        p,y,mask=e.serialize(raw)
        a,b=[e.ref.layout(raw,buf,e.ROM,k) for buf,k in zip(p,e.KINDS)]
        for q in a:
            outcome,w,t=e.audit(a[q][0],y[q])
            state,v,_=e.audit(b[q][0],y[q])
            assert outcome==state=='YES'
            if v==w:continue
            assert w[0]==0x3e80 and v[0]==0x3e81
            changes.append(dict(name=name,q=q,duplex=w[0],sign=v[0],nearest=t[0]))
    assert [r['q'] for r in changes]==[-1,1,2]*2
    assert [r['nearest']-0x3e80 for r in changes]==[0,1,1,0,0,1]
    return dict(status='PASS',caps=caps(),changed=changes)
if __name__=='__main__':
    assert __debug__
    print(json.dumps(run(),sort_keys=True,indent=2))
