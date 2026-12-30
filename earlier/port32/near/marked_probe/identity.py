"""Self-contained four-stream verification. Uses only .raw and .port files.
No producer code, coefficient generator, mathematical library beyond stdlib,
upstream implementation, ledger, network or other project is read.
Run python3 -IBS identity.py and compare direct.json byte for byte.
"""
from hashlib import sha256
from pathlib import Path
from math import factorial
from functools import cache
import sys,struct,json
HERE=Path(__file__).resolve().parent/'records'
def need(v,tag):
    if not v:raise ArithmeticError(tag)
def sha(b):return sha256(b).hexdigest()
Q=1<<704
DEG=224
TICKS=tuple(x for x in range(-16,17)if x)
FACT=(1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13)
need(2*Q*4**(DEG+1)<factorial(DEG+1),'absolute tail')
@cache
def exp_bounds(t):
    need(type(t)==int and abs(t)<=2048,'scale')
    if t==0:return Q,Q
    low=high=Q
    for j in range(DEG,0,-1):
        a,b=(low,high)if t>=0 else(high,low)
        low=Q+t*a//(512*j)
        high=Q-((-t*b)//(512*j))
    return low-1,high+1
@cache
def floor_exp(t,F):
    lo,hi=exp_bounds(t)
    need(lo>0 and (lo>>(704-F))==(hi>>(704-F)),'floor')
    return lo>>(704-F)
def rows(raw):
    need(len(raw)==20480,'length')
    g=[[0]*5 for k in range(256)]
    for k,*v in struct.iter_unpack('<5h',raw):
        need(-128<=k<=127 and all(-128<=x<=128 for x in v),'domain')
        for j,x in enumerate((1,*v)):g[k+128][j]+=x
    need(all(a[0]>0 for a in g) and all(any(row[j]for row in g)for j in range(1,5)),'fixture')
    return g
def registry(g):
    result=[[],[]]
    flags=0
    for i,q in enumerate(TICKS):
        values=[sum(floor_exp((k-128)*q,250)*x for k,x in enumerate(col))for col in zip(*g)]
        d,*v=values
        if d<=max(map(abs,v))*(1<<128)<64*d:
            result[1].append(q)
            flags+=1<<i
        else:
            number=0
            for x in reversed(v):
                a=abs(x)<<129
                e=0
                while a>=d<<(10+e):e+=1
                m,r=divmod(a,d<<e)
                need(e<128 and m<1024,'ordinary field')
                number=(number<<18)+(int(x<0)<<17)+(e<<10)+(m|int(r>0))
            result[0].append(number.to_bytes(9,'little'))
    normal,marks=result
    need(marks==[-1,1]and flags==98304,'marked positions')
    width=min(42,(505-9*len(normal))//(4*len(marks)))
    need(width==29,'width')
    buf=bytearray([len(marks),width,0])+flags.to_bytes(4,'little')+b''.join(normal)
    p=[1<<480]
    for j in range(255):p.append(p[-1]*floor_exp(1,480)>>480)
    encoded={}
    for q in marks:
        weights=p if q>0 else p[::-1]
        d,*v=[sum(x*y for x,y in zip(weights,col))for col in zip(*g)]
        encoded[q]=[(z<<352)//d for z in v]
        for word in encoded[q]:
            buf.extend(word.to_bytes(29,'little',signed=True))
    need(len(buf)==509,'layout')
    return bytes(buf).ljust(15872,b'\0'),encoded
def sq(a,b):
    need(a<=b,'bound order')
    return 0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b)
def direct(g):
    l=[0]*5;h=[0]*5
    for k,row in enumerate(g,-128):
        a,b=exp_bounds(k)
        for i,x in enumerate(row):
            l[i]+=min(a*x,b*x);h[i]+=max(a*x,b*x)
    d,e=l[0],h[0]
    xl=[min((u<<526)//d,(u<<526)//e) for u in l[1:]]
    xh=[max(-((-u<<526)//d),-((-u<<526)//e)) for u in h[1:]]
    S=1<<400
    need(S//2<xl[0]<=xh[0]<S and all(-S//2<a<=b<S//2 for a,b in zip(xl[1:],xh[1:])),'unit nearest word')
    # Slack for (1,0,0,0) in least BF16 units is 200 y0 - 100 - 99 sum(y_i^2).
    norms=[sq(a,b)for a,b in zip(xl,xh)]
    low=200*xl[0]*S-100*S*S-99*sum(b for a,b in norms)
    high=200*xh[0]*S-100*S*S-99*sum(a for a,b in norms)
    need(low>0 or high<0,'strict opposite sign sought')
    margin=[low>>544,-((-high)>>544)]
    need(margin[0]>0 or margin[1]<0,'visible separation')
    return dict(q=1,nearest=[1,0,0,0],verdict='YES'if low>0 else'IMPOSSIBLE',slack_q256=margin,
                coordinates_q400=list(zip(xl,xh)))
def quant(rec,F):
    ans=[]
    for x,y in rec['coordinates_q400']:
        need(x>>(400-F)==y>>(400-F),'ideal floor')
        ans.append(x>>(400-F))
    return ans
def run():
    report={}
    for group in ('mass','side'):
        both=[]
        for label in ('yes','no'):
            name=group+'_'+label
            raw=(HERE/(name+'.raw')).read_bytes()
            g=rows(raw)
            packet,code=registry(g)
            need(packet==(HERE/(name+'.port')).read_bytes(),'reconstruction')
            x=direct(g)
            need(x['verdict']==('YES'if label=='yes'else'IMPOSSIBLE'),'sign')
            need(code[1]==quant(x,226),'ideal floor equals deployed floor on these fixtures')
            both.append((g,packet,x))
            report[name]={'raw':sha(raw),'packet':sha(packet),'marked':code,'exact':x}
        (a,b,x),(c,d,y)=both
        need((b==d)==(group=='mass'),'complete equality')
        if group=='mass':
            p=[1]
            for f in FACT:p=[s-t for s,t in zip([0]*f+p,p+[0]*f)]
            need(all(i[1:]==j[1:]for i,j in zip(a,c)),'numerator columns')
            need([j[0]-i[0]for i,j in zip(a,c)]==[0]*35+p+[0]*(221-len(p)),'mass')
            same=[F for F in range(231)if quant(x,F)==quant(y,F)]
            need(same==list(range(230)),'ideal collision length')
            report['ideal_q1_floor']=dict(first_distinct=230,last_equal=229)
    return report
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
