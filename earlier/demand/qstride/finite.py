"""Independent controls over the fixed scalar grid and complete high powers."""
from pathlib import Path
from dataclasses import replace
import hashlib
import json
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stride as S
from stride import bill, branch, gate, need

Q = 1 << 656
B = 1 << 328

class Direct:
    def op(self,k,*args):
        return gate.OPS[k](*args)
    def debit(self,k):
        need(k=='rom',k)


def full(inc):
    a=[Q]
    for t in range(256):
        a.append(a[-1]*inc//Q)
    return [divmod(x,B) for x in a]


def known(powers, rows):
    return tuple(sum((powers[k][0]*B+powers[k][1])*x[j]for k,x in rows)for j in range(5))


def control():
    m=gate.Meter(10**8)
    totals={}
    peak=0
    old=[]
    w={}
    rows=[(j,(j+1,(j%3)-5,(-1)**j*256,0,j-128))for j in range(257)]
    for i,inc in enumerate(branch._STEPS):
        w[i]=full(inc)
        h,l=S.UNIT
        c=m.credits
        step=S.part(m.op,inc)
        for k in range(1,257):
            h,l=S.advance(m.op,(h,l),step)
            need((h,l)==w[i][k],"direct arithmetic")
        old.append(m.credits-c)
        for neg in [False,True]:
            powers=w[i][::-1] if neg else w[i]
            need(known(powers,rows)==branch._high(inc,neg,rows),'frozen high')
    need(len(set(old))==1, 'constant reference walk')
    counts={}
    for key in S.POLICIES:
        tab=S.initialize(key)
        need(tab==S.initialize(key),'rebuild')
        # Recheck a complete archive by regenerating the table, never by trusting its tag.
        if tab.size!=1328:
            g=bytearray(tab.arrays[0])
            g[0]^=1
            corrupt=replace(tab,arrays=(bytes(g),*tab.arrays[1:]))
            need(corrupt!=tab,'altered archive')
        stride_hits=0
        dense=[]
        singles=0
        costs=[]
        for i,inc in enumerate(branch._STEPS):
            stride=S.POLICIES[key][i]
            block=tab.arrays[i]
            take=[t for t in range(2,257)if stride and t%stride==0]
            need(len(block)==84*len(take),'width')
            for idx,t in enumerate(take):
                need(S.read(block,idx)==w[i][t],'table weight')
            stride_hits+=len(take)
            for neg in [False,True]:
                powers=w[i][::-1] if neg else w[i]
                m=gate.Meter(10**7)
                data=S.walk(inc,neg,rows,stride,block,m)
                need(data==powers,'dense')
                dense.append(m.credits)
                total=S.high(inc,neg,rows,i,tab,m)
                need(total==known(powers,rows),'sums')
                peak=max(peak,m.width)
                for k in range(257):
                    got=S.walk(inc,neg,[rows[k]],stride,block,Direct())
                    need(got==[powers[k]],'singleton')
                    singles+=1
                for lo,hi,step in [(0,257,4),(1,256,6),(0,250,5),(2,257,11),(115,256,13)]:
                    sparse=rows[lo:hi:step]
                    m=gate.Meter(10**7)
                    data=S.walk(inc,neg,sparse,stride,block,m)
                    need(data==powers[lo:hi:step],'holes')
                    costs.append(m.credits)
        need(max(dense+costs)<old[0],'price')
        totals[key]=dict(table_bytes=tab.size,init=tab.startup,anchors=stride_hits,init_multiplier=tab.init_multiplier,
                   init_bits=tab.init_bits,singletons=singles,dense_32=dense,pattern_peak=max(costs),
                   table_sha256=hashlib.sha256(b''.join(tab.arrays)).hexdigest())
    return dict(frozen_walk=old[0],constant_count=16,policies=totals,observed_combined_bits=peak)


if __name__=='__main__':
    print(json.dumps(control(),indent=2,sort_keys=True))
