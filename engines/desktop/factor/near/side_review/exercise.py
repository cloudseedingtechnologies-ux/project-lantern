"""Independent off-line polynomial, wire generation, enclosure and nearestness checks."""
from hashlib import sha256
from pathlib import Path
from functools import cache
from bisect import bisect_left
from collections import Counter
import json,struct,sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'factor_review')]
import side_ref as s
import factor_ref as vote
from controls import cases,poly
def sha(b):return sha256(b).hexdigest()

@cache
def floor768(t):
    # Exact Taylor rational. Subsequent term ratios are at most 4/210.
    n=d=1
    for j in range(208,0,-1):
        d*=512*j
        n=t*n+d
    a=512*209
    b=2*abs(t)**209
    low=((a*n-b)<<768)//(a*d)
    assert low==((a*n+b)<<768)//(a*d)
    return low

def midpoint(x,f):
    t=(abs(x)+(1<<(f-2)))>>(f-1)
    h=max(0,t.bit_length()-9)
    if 0<t<1<<134 and t%(2<<h)==1<<h and abs(abs(x)-(t<<(f-1)))<=1:
        return t

def groups(raw):
    g={}
    for k,*v in struct.iter_unpack('<5h',raw):
        if k not in g:g[k]=[0]*5
        for j,a in enumerate([1,*v]):g[k][j]+=a
    return g

def moment(g,w):
    return [sum(w[k]*row[j] for k,row in g.items()) for j in range(5)]

def marked(g,q):
    # Signed-order split recurrence, including empty keys before the first occupied key.
    step=floor768(abs(q))>>112
    a,b=divmod(step,1<<328)
    ys=[1<<656]
    for _ in range(256):
        c,d=divmod(ys[-1],1<<328)
        ys.append(a*c+((a*d+b*c+((b*d)>>328))>>328))
    return moment(g,{k:ys[128+(k if q>0 else -k)] for k in g})

def constant(g,i):
    one=next(iter(g.values()))
    if all(one[i+1]*v[0]==v[i+1]*one[0]for v in g.values()):return (one[i+1]<<126,one[0])
    return None

def truth(g,q):
    exact={k:floor768(k*q) for k in g}
    d,*n=moment(g,exact)
    ans=[]
    for j,v in enumerate(n):
        fixed=constant(g,j)
        if fixed:num,den=fixed;rad=0
        else:
            # Weight > 2^762 at Q768. Max deviation 256 gives absolute mean error < 2^-628.
            num,den=v<<754,d<<628
            rad=d
        a=vote.closest(num-rad,den)[0];b=vote.closest(num+rad,den)[0]
        assert a==b
        ans.append((num,den,rad,a))
    return ans

def build(raw):
    g=groups(raw)
    mask=sum(1<<j for j in range(4) if not any(v[j+1]for v in g.values()))
    wire=bytearray(15872)
    original={}
    paths={}
    for q in s.QUERIES:
        d,*n=moment(g,{k:floor768(k*q)>>518 for k in g})
        hard=d<=max(map(abs,n))<<128<64*d
        extra=None
        if hard:
            d,*n=marked(g,q)
        f=498 if hard else 102
        xs=[(v<<(126+f))//d for v in n]
        original[q]=(tuple(xs),f,2,mask)
        actions=[]
        for i,x in enumerate(xs):
            t=midpoint(x,f)
            if mask>>i&1:word='zero'
            elif hard:word='unknown' if t else 'marked'
            elif not t:word='away'
            else:
                sign=1 if n[i]>0 else -1
                gap=(abs(n[i])<<127)-d*t
                if abs(gap)>d>>109:word='q250'
                elif not gap and constant(g,i):word='tie'
                else:
                    if extra is None:extra=marked(g,q)
                    den=extra[0]
                    hi,lo=divmod(den,1<<328)
                    gap=(abs(extra[i+1])<<127)-((hi*t)<<328)-lo*t
                    word='q656' if abs(gap)>den>>512 else 'unknown'
                if word!='unknown':xs[i]=sign*((t<<101)+(gap>0)-(gap<0))
            actions.append(word)
        paths[q]=tuple(actions)
        slot=bytes([mask,int(hard)])+b''.join(x.to_bytes(63,'little',signed=True)for x in xs)+bytes(2)
        h=(2*(abs(q)-1)+int(q>0))*256
        wire[h:h+256]=slot
    return bytes(wire),original,paths,g

def negatives(raw,p,rom):
    tested=Counter()
    def reject(raw,p,rom,reason):
        try:s.layout(raw,p,rom)
        except ValueError:tested[reason]+=1
        else:raise ArithmeticError(reason)
    for i in [0,1,2,63,64,65,128,191,253,254,255,256,257,258,321,384,447,510,511,8191,8192,15871]:
        b=bytearray(p);b[i]^=1
        reject(raw,b,rom,'wire')
    reject(raw,p[:-1],rom,'short')
    reject(raw,p+b'x',rom,'long')
    reject(raw,p,rom[:-1]+b'x','rom')
    reject(raw[:-1],p,rom,'rows')
    _,base,_,_=build(raw)
    b=bytearray(p)
    for j,x in enumerate(base[1][0]):
        off=258+63*j
        b[off:off+63]=x.to_bytes(63,'little',signed=True)
    reject(raw,b,rom,'uncorrected midpoint')
    return tested

def run():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    rom=s.table()
    totals=Counter();lanes=Counter();shifts=Counter();records=[];diff=[];witness={}
    p=poly(36)
    sums=[sum(v*(floor768(k+j-128)>>518)for j,v in enumerate(p)) for k in (23,24)]
    assert sums==[-57,-57]
    for name,raw in cases():
        packet,prior,expected,g=build(raw)
        a=s.layout(raw,packet,rom)
        yes=s.certified(raw,packet,rom)
        ch=s.routes(raw,packet,rom)
        assert ch==expected
        ledger=Counter()
        for q in s.QUERIES:
            (x,f,r,m),visit=a[q]
            assert visit==[abs(q)] and yes[q]==('unknown' not in ch[q])
            if f==498:assert a[q][0]==prior[q]
            old=vote.analyze(prior[q])
            new=vote.analyze(a[q][0])
            assert old['result']==new['result']
            impact=truth(g,q)
            target=[expected for num,den,rad,expected in impact]
            assert not yes[q] or new['words']==target
            for i,(u,d,rho,w) in enumerate(impact):
                allowed=0 if m>>i&1 else r
                assert abs(x[i]*d-(u<<f))+(rho<<f)<=allowed*d
                shifts[x[i]-prior[q][0][i]]+=1
                if u+rho<0 and not w:
                    assert new['words'][i]==0
                    totals['canonical_zero_for_negative_lane']+=1
            if old['words']!=new['words']:
                diff.append(dict(name=name,q=q,old=old['words'],new=new['words'],nearest=target,
                                 verdict=new['result'],shifts=[v-w for v,w in zip(x,prior[q][0])]))
            if q==1 and name in ('four_sides','shared_tie','true_ties','tiny_sign'):
                witness[name]=dict(routes=ch[q],old=old['words'],new=new['words'],nearest=target)
            delivered=new['result']=='YES'
            ledger.update([new['result']])
            ledger.update(calls=1,certified=int(yes[q]),high_walks=int(f==102 and any(k in ('q656','unknown')for k in ch[q])),
                old_nonnearest=int(delivered and old['words']!=target),new_nonnearest=int(delivered and new['words']!=target),
                changed_delivery=int(delivered and old['words']!=new['words']))
            lanes.update(ch[q])
        records.append(dict(name=name,raw=sha(raw),packet=sha(packet),counts=dict(ledger)))
        totals+=ledger
        if name=='four_sides':
            negative=negatives(raw,packet,rom)
            assert witness[name]['routes']==('q656',)*4
            assert witness[name]['new']==[0x3e81,0x3e80,0xbe81,0xbe80]
    assert sum(abs(int(k))==2 for k in shifts)>0
    return dict(status='PASS',totals=totals,lanes=lanes,shifts=shifts,records=records,changed=diff,
                witness=witness,matched_shifts=sums,rejected=negative)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
