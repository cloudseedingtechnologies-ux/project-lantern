"""Open transfer check. Scores on fixed two-way cells separated by log(256).
No load of any external data. Aligned and unaligned residual tests are separate."""
import sys,random,hashlib,json
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fixtures as fx, lantern as le, dense
from replay import isbf,bfhex
from lift import Lift
from energy import Bank
need=le.require
def data(f):
    r=random.Random(923371+f);rows=[]
    for i in range(512):
        a=tuple(r.randint(-8,8) for j in range(3))
        b=[0]*61
        for j in r.sample(range(61),4):b[j]=r.choice((-1,1))
        b=tuple(b)
        v=[r.randint(-16,16) for j in range(64)]
        if f==0:v=[r.randint(-9,9)+(-1 if j%2 else 1)*5 for j in range(64)]
        if i in (1,3):
            a=tuple(-j for j in rows[-1][0]);b=tuple(-j for j in rows[-1][1])
        if f==2 and i%2:
            v=[-j for j in rows[-1][2]]
            if i>3:a=tuple(max(-8,min(8,j+r.choice((-1,0,0,1)))) for j in rows[-1][0])
        rows.append((a,b,tuple(v)))
    return rows
def collision():
    out=[]
    for mult in (1,-1):
        st=Lift(6);v=[];scores=[];cross=0
        for s,t in [(1,1),(1,-1),(-1,1),(-1,-1)]:
            b=(2*s,2*t)+(0,)*59
            x=(16*mult*s*t,)+(0,)*63
            v.append(x);scores.append(128*(s+t))
            st.append((0,0,0),b,x)
            cross+=b[0]*b[1]*x[0]
        digest=hashlib.sha256(repr((st.Z,st.H,st.M,st.cov.n,st.cov.g,st.cov.s)).encode()).hexdigest()
        r=(4,4)+(0,)*59
        P=st.project(1,(0,0,0),range(2,7))
        for j in range(2,7):
            (ok,z,width),packed=st.answer(P,1,16,j,st.cov.cap(),r)
            need(not ok and le.n2(z)==0,'collision must defer')
        # For this family the sign is the missing mixed coefficient.
        z=((219 if cross>0 else -219)*le.S//1024,)+(0,)*63
        reader=dense.prepare(scores,v)
        need(isbf(z) and reader.check(z)==1 and reader.check((0,)*64)==-1,'repair')
        out.append(dict(state_digest=digest,extra_integer=cross,first_bf16=bfhex(z[0]),error_ppb_upper=reader.radius(z)))
    need(out[0]['state_digest']==out[1]['state_digest'],'summary separation')
    return out

def run(dest):
    dest.mkdir(mode=0o700,exist_ok=False)
    rec=(dest/'transfer.jsonl').open('x')
    totals={};sha=hashlib.sha256()
    for f,family in enumerate(fx.FAMILIES):
        rows=data(f)
        sha.update(repr(rows).encode())
        for wide in (False,True):
            route='two_cell' if wide else 'plain'
            spec=[('e',Bank(),(3,4)),('j',Lift(6),(3,4,6))]
            scores_k=[];values=[]
            for n,(a,b,v) in enumerate(rows,1):
                need(sum(map(abs,b))==4 and max(map(abs,b))==1,'mixed support')
                count=256 if wide and n<=2 else 1
                for repeat in range(count):
                    scores_k.append(fx.wire(a,b));values.append(v)
                    for _,st,levels in spec:st.append(a,b,v)
                if n not in (128,512):continue
                need(len(scores_k)<=1024,'size')
                cap=spec[0][1].cov.cap()
                for draw,T,g,u,r in fx.queries(f+9,n):
                    sha.update(repr((draw,T,g,u,r)).encode())
                    if g==0:P={k:st.project(T,u,levels) if k=='j' else st.project(T,u,r,levels) for k,st,levels in spec}
                    q=fx.request(u,r,g)
                    scores=[le.dot(q,k)//64 for k in scores_k]
                    if wide:need(max(scores[:512])>=0>=min(scores[512:]),'span')
                    oracle=dense.prepare(scores,values)
                    counts=Counter(calls=1);row={}
                    for k,st,levels in spec:
                        for l in levels:
                            (ok,z,_),_=st.answer(P[k],T,g,l,cap,*([r] if k=='j' else []))
                            verdict=oracle.check(z)
                            need(isbf(z) and verdict!=0 and (not ok or verdict==1),'transfer')
                            name=k+'6'+str(l)
                            counts[name]+=int(ok)
                            counts[name+'_accurate']+=int(verdict==1)
                            row[name]=[int(ok),verdict,oracle.radius(z),''.join(map(bfhex,z))]
                    for tag in (route,route+'_'+family,route+'_g'+str(g),route+'_n'+str(n)):
                        totals.setdefault(tag,Counter()).update(counts)
                    rec.write(json.dumps([route,family,n,draw,T,g,row],sort_keys=True,separators=(',',':'))+'\n')
    rec.close()
    need(totals['plain']['calls']==432 and totals['two_cell']['calls']==432,'calls')
    obj=dict(receipt_sha256=hashlib.sha256((dest/'transfer.jsonl').read_bytes()).hexdigest(),
        counts=totals,latent_sha256=sha.hexdigest(),unexpected_false_certificates=0,collision=collision())
    (dest/'transfer.json').write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    print('PASS',obj['receipt_sha256'])
if __name__=='__main__':run(Path(sys.argv[1]))
