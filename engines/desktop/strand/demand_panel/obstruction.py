"""Independent count-moment obstruction at ten exact physical pairs."""
import argparse
import json
import math
import struct
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify as v

def profile(raw):
    return (v.group(raw),v.group(b''.join(
        struct.pack('<5h',k,*map(abs,words))
        for k,*words in struct.iter_unpack('<5h',raw))))

def proof(data):
    tests=[]
    for i in range(10):
        (a,_,s,qs),(b,_,t,qt)=data[2*i:2*i+2]
        v.check(qs==qt,'paired order')
        (g,u),(h,w)=profile(s),profile(t)
        v.check(g.keys()==h.keys(),'support')
        for k in g:
            v.check(g[k][1:]==h[k][1:] and u[k][1:]==w[k][1:],'same signed and absolute sums')
        diff = sorted((k,h[k][0]-g[k][0])for k in g if h[k][0]!=g[k][0])
        first,base=diff[0]
        d=len(diff)-1
        v.check(d in (6,7) and abs(base)==1 and
                diff==[(first+j,base*(-1)**j*math.comb(d,j))for j in range(d+1)],
                'exact binomial difference')
        moments=[[sum(k**m*group[k][0]for k in group)for m in range(d+1)]
                 for group in (g,h)]
        v.check(moments[0][:-1]==moments[1][:-1] and
                moments[1][-1]-moments[0][-1]==(-1)**d*base*math.factorial(d),
                'moment identities')
        q=qs[(1,2,4,8,16,32)[i%6]-1]
        z1,z2=[v.resolve(v.enclose(group,q))for group in (g,h)]
        v.check(z1['words']==z2['words'] and z1['decision']!=z2['decision'],'opposite decisions')
        tests.append(dict(first=a,second=b,inputs=[v.digest(s),v.digest(t)],q=q,
                          decisions=[z1['decision'],z2['decision']],same_nearest=z1['words'],
                          first_separating_moment=d,keys=len(h),change=diff,moments=moments))
    return dict(status='PASS',reader='count moments + signed sums + absolute sums + key support',
                pairs=tests)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',default='00'*32)
    seed=bytes.fromhex(parser.parse_args().seed)
    receipt=proof(list(v.cases(seed)))
    receipt.update(seed=seed.hex())
    print(json.dumps(receipt,sort_keys=True,separators=(',',':')))
