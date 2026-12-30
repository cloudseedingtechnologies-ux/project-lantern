"""Offline witness check. Standard library only. Never call this from a prospective reader."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import accumulate
from pathlib import Path
from runpy import run_path
import argparse,json,struct

S=1<<720

def check(ok,why):
    if not ok:
        raise ValueError(why)

@lru_cache(None)
def radix(k):
    # Bound exp(k/512) by consecutive 720-bit fixed-point endpoints or nearly so.
    # k <= 4. Starting with the first omitted term, each ratio is at most 1/128.
    check(1<=k<=4,'multiplier')
    den=num=1
    for n in range(1,97):
        den*=512*n
        num=num*(512*n)+k**n
    top=den*512*97
    excess=2*k**97
    return S*num//den,-(-(S*(num*512*97+excess))//top)

def interval(values,k):
    if not any(values):
        return 0,0
    a,b=radix(abs(k))
    lo=hi=0
    for c in reversed(values) if k>0 else values:
        lo=lo*(a if lo>=0 else b)//S+c*S
        hi=-((-hi)*(b if hi>=0 else a)//S)+c*S
    check(lo<=hi,'interval')
    return lo,hi

def ab(bounds):
    lo,hi=bounds
    return (0 if lo<=0<=hi else min(abs(lo),abs(hi))),max(abs(lo),abs(hi))

def sign(u):
    lo,hi=u
    check(lo>0 or hi<0 or lo==hi==0,'inconclusive signed witness')
    return '+' if lo>0 else '-' if hi<0 else '0'

def order(p):
    if not any(p):
        return None
    j=0
    while sum(p)==0:
        p=list(accumulate(p))[:-1]
        j+=1
    return j

def group(rows,meta,axis):
    a,b=axis
    out=defaultdict(lambda:[0]*5)
    for x,y,*lanes in rows:
        v=out[a*x+b*y]
        v[0]+=1
        for j,i in enumerate(meta['order']):
            v[i+1]+=4*lanes[j]*meta['signs'][j]-meta['base'][i]
    check(min(out)>=-512 and max(out)<512,'score span')
    return [[out[i][j] for i in range(-512,512)]for j in range(5)]

def cusp(n0,n1,d):
    # In BF16 subnormal units these two true magnitudes are n0/d and n1/d.
    u,v=ab(n0)
    a,b=ab(n1)
    u,v,a,b=[z<<124 for z in (u,v,a,b)]
    l,h=d
    check(0<u and 2*v<l and 2*a>h and 2*b<3*l,'nearest coordinates')
    m,M=ab((a-h,b-l))
    check(min(a,l)>0 and max(abs(10*m-b),abs(10*M-a))*10**11<a,'proximity')
    if 100*M*M+99*v*v<=a*a:
        return 'pass'
    if 100*m*m+99*u*u>b*b:
        return 'impossible'
    raise ValueError('undecided cusp')

def wire(rows):
    raw=bytearray()
    for row in rows:
        raw.extend(sum((t+128)<<(9*i) for i,t in enumerate(row)).to_bytes(7,'little'))
    return bytes(raw).ljust(20480,b'\0')

def audit(seed):
    mod=run_path(str(Path(__file__).with_name('generate.py')))
    catalog=[]
    seen=set()
    groups={}
    for name,family,rows,queries,meta in mod['draw'](seed):
        tag=meta['tag']
        check(len(rows)==2048 and all(type(r)is tuple and len(r)==6 and
              all(type(t)is int and -128<=t<=128 for t in r)for r in rows),'row shape')
        j=len(set(r[:2] for r in rows))
        check(550<=j<=1024 and 6<=len(queries)<=12 and
              len(set(queries))==len(queries) and
              all(type(q)is tuple and 1<=abs(q[0])+abs(q[1])<=16 for q in queries),'wire')
        raw=sha256(wire(rows)).hexdigest()
        check(raw not in seen and tag not in groups,'duplicate')
        seen.add(raw)
        info=dict(name=name,tag=tag,family=family,sites=j,wire=raw,
                  rows16=sha256(b''.join(struct.pack('<6h',*r) for r in rows)).hexdigest(),
                  queries=queries,axes=[])
        for axis in [meta['q']]+([meta['r']] if family=='fork' else []):
            score=group(rows,meta,axis)
            if axis==meta['q']:
                groups[tag]=score
            d,*r=score
            orders=[order(z) for z in r]
            keys=range(1,16//(abs(axis[0])+abs(axis[1]))+1)
            proof={}
            near=[]
            for k in [*keys,*(-k for k in keys)]:
                check(tuple(k*a for a in axis)in queries,'absent axial address')
                w=interval(d,k)
                check(w[0]>0,'denominator')
                dots=[interval(z,k) for z in r]
                proof[k]=''.join(sign(z)for z in dots)
                near.append(''.join('0' if z==(0,0) else 'Y' if
                            ab(z)[1]*(1<<348)<512*w[0] else '.' for z in dots))
                if family=='ulp' and k==1:
                    verdict=info['ulp']=cusp(dots[0],dots[1],w)
                    check(verdict==('pass' if tag in ('ulp9_1','ulp11_0') else 'impossible'),
                          'cusp verdict')
            info['axes'].append(dict(q=axis,order=orders,signs=proof,
                                      below348=dict(zip(proof,near))))
        catalog.append(info)
    return catalog,groups

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',default=bytes(range(32)).hex())
    seed=bytes.fromhex(parser.parse_args().seed)
    catalog,groups=audit(seed)
    verify(catalog,groups)
    print(json.dumps(dict(seed=seed.hex(),rows=catalog),sort_keys=True,separators=(',',':')))

def verify(catalog,g):
    idx={v['tag']:v for v in catalog}
    check(len(idx)==24 and sum(len(x['queries'])for x in catalog)==260,'panel size')
    for a,b in (('wide1','wide-1'),('edge558','edge559'),
                ('ulp9_0','ulp9_1'),('ulp11_0','ulp11_1')):
        check(g[a][0]!=g[b][0] and g[a][1:]==g[b][1:] and
              idx[a]['queries']==idx[b]['queries'],'ballast isolation')
    def diff(p,q):
        return order([a-b for a,b in zip(p,q)])
    for w in (9,11):
        check(diff(g['ulp%d_0'%w][0],g['ulp%d_1'%w][0])==6,'ballast moments')
    check(diff(g['dual1'][2],g['dual-1'][2])==62 and
          diff(g['single1'][1],g['single-1'][1])==64,'hidden midpoint changes')
    for j,k in enumerate((68,64)):
        p=g['echo'+str(j)]
        check(diff(p[1],p[2])==k+5,'hidden lane change')
    for tag in ('switch0','triple0'):
        s=idx[tag]['axes'][0]['signs']
        n=3 if tag=='switch0' else 4
        check(all(s[i][0]!=s[i+1][0] for i in range(1,n)),'crossings')
    for x in catalog:
        for j,a in enumerate(x['axes']):
            if x['family']=='fork':
                check(a['order'][j] in (65,67) and a['order'][1-j]<7,'opposite axis')
            if x['family']=='exact':
                check(set(a['signs'].values())=={'0000'},'exact cancellation')
            else:
                check(all('Y' in a['below348'][k]for k in (-1,1)),'deep residual')
    check(idx['dual1']['axes'][0]['signs'][1][1]!=idx['dual-1']['axes'][0]['signs'][1][1]
          and idx['single1']['axes'][0]['signs'][1][0]!=idx['single-1']['axes'][0]['signs'][1][0],
          'paired signs')
    n=sum(s.count('Y') for v in catalog for a in v['axes'] for s in a['below348'].values())
    check(n==108,'sub-threshold contacts')

if __name__=='__main__':
    main()
