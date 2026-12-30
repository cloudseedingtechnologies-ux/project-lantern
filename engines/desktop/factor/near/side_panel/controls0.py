"""Supplementary checks for the zero-seed pilot. No candidate imports or outputs."""
from pathlib import Path
import json,runpy,hashlib
from io import BytesIO
import lzma
H=Path(__file__).resolve().parent
v=runpy.run_path(str(H/'verify.py'))
need=v['need'];Q=v['Q']
def direct(x):
    s=32768 if x<0 else 0
    x=abs(x)
    e=max(x.bit_length()-8-v['B'],0)
    d=Q<<e
    a,b=divmod(x,d)
    return s+128*e+a+int(b*2>d or (b*2==d and a%2==1))
hits=[]
for i in range(0x3f80):
    a,b=map(v['decode'],(i,i+1))
    m=(a+b)*Q//2
    if (a+b)%(1<<116)==0:hits.append(i)
    for s in (1,-1):
        for x in (m-1,m,m+1):
            w,t=v['nearest'](s*x)
            need(w==direct(s*x) and t==(x==m),'independent rounding')
need(hits==list(range((127-10)*128,0x3f80)),'reachable exact midpoints')
class Label:
    def __init__(self,data):self.data=data
    def read_bytes(self):return self.data
class Fixture:
    def __init__(self):
        src=list(v['streams'](None))
        self.buf=lzma.compress(b''.join(r for _,_,r,_ in src),preset=0)
        self.records=[dict(name=n,family=f,raw=v['digest'](r),queries=q)for n,f,r,q in src]
    def __truediv__(self,name):
        if name=='streams.xz':return BytesIO(self.buf)
        if name=='streams.json':return Label(json.dumps(self.records).encode())
        raise KeyError(name)
f=Fixture()
r=v['run'](f,True)
rows=r['rows']
alt=0
for row in rows:
    for t in row['targets'].values():
        for (a,b),w in zip(t['Y'],t['nearest']):
            need(direct(a)==w==direct(b),'raw intervals')
        for j,h in t['valid_adjacent']:
            alt+=1
            u=t['nearest'].copy()
            u[j]=h
            need(v['decode'](u[j])!=v['decode'](t['nearest'][j]),'different value')
            # A separate, conservative inequality using outward error and inward norm.
            err=base=0
            for (a,b),w in zip(t['Y'],u):
                z=Q*v['decode'](w)
                err+=max(abs(z-a),abs(z-b))**2
                base+=0 if a<=0<=b else min(abs(a),abs(b))**2
            need(100*err<=base,'neighbor bound')
        t.pop('Y')
        t.pop('margin')
r['source']='pilot zero'
need((json.dumps(r,sort_keys=True,separators=(',',':'))+'\n').encode()==(H/'verify.log').read_bytes(),'external replay')
def reject(call,msg):
    try:call()
    except ArithmeticError as e:
        need(str(e)==msg,'unexpected rejection')
        return msg
    raise ValueError(msg)
neg=[]
f.records[0]['raw']='0'*64
neg.append(reject(lambda:next(v['streams'](f)),'raw SHA-256'))
rows[0]['targets'][1]['nearest']=rows[1]['targets'][1]['nearest']
neg.append(reject(lambda:v['opposite'](rows),'two changed words'))
name,_,q,_,_,lanes=r['contacts'][0]
w=rows[20]['targets'][q]['nearest']
need(name=='side20' and len(lanes)==2,'calibration')
k=lanes[0][0];w[k]=rows[21]['targets'][q]['nearest'][k]
need(len(v['changes'](w,rows[21]['targets'][q]['nearest']))==1,'split lanes')
print(json.dumps(dict(status='PASS',signed_rounding_probes=6*0x3f80,reachable_positive_midpoints=len(hits),
                      valid_non_RNE_alternatives=alt,wrong_controls=neg,external='byte match'),sort_keys=True))
