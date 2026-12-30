"""Run in a fresh location via python3 -IBS replay.py OUTPUT_DIRECTORY."""
import json,sys,hashlib
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lantern as le, fixtures as fx, dense
base=Path(__file__).resolve().parent
need=le.require

@lru_cache(None)
def weight(p,t):
    return le.evalp(p,t,256)
def stats(pack,scores,p):
    weights=[weight(p,t) for t in scores]
    need(min(weights)>0,'positive weights')
    return le.unpack(le.dot(pack,weights))

def full(pack,scores):
    bound=max(map(abs,scores))
    out={}
    if bound<=256:
        q=stats(pack,scores,(1024,1112,469))
        # v2.1 *ball* only. No comparison to a full union of prior paths.
        out['v21_ball']=le.decide(q,F(9,5320))
    if bound<=512:
        r=1 if bound<=256 else 2
        p,e=le.poly_data[r,4]
        out['full4']=le.decide(stats(pack,scores,p),e*e/(1-e*e))
    # v2.1 Taylor ladder over [-1,1] if applicable. Else use true score cap.
    width=F(max(bound,256),256)
    def ratio(t):
        q=1+t+t*t/2+t**3/6+t**4/24
        l,h=le.exp_bound(-t)
        return q*l,q*h
    out['taylor4']=le.decide(stats(pack,scores,(24,24,12,4,1)),le.tile(ratio(width)[0],ratio(-width)[1]))
    return out

def isbf(z):
    return len(z)==64 and all(abs(w)<=le.S and w%(1<<max(0,abs(w).bit_length()-8))==0 for w in z)

def bfhex(w):
    a=abs(w)
    if a<128:b=a
    else:
        j=a.bit_length()-8
        b=((j+1)<<7)+((a>>j)-128)
    return '%04x'%(b+32768*(w<0))

def run(dest):
    dest.mkdir(mode=0o700,exist_ok=False)
    need(json.loads((base/'fixtures.json').read_text())==json.loads(json.dumps(fx.protocol())),'fixtures')
    report={}
    rec=(dest/'receipts.jsonl').open('x')
    def bump(tag,counts):
        report.setdefault(tag,Counter()).update(counts)
    for f,family in enumerate(fx.FAMILIES):
        rows=fx.rows(f)
        states={m:le.Sketch(m) for m in (3,4,5)}
        wires=[fx.wire(a,b) for a,b,_ in rows]
        val=[v for a,b,v in rows]
        packs=list(map(le.pack,val))
        for n,(a,b,v) in enumerate(rows,1):
            need(fx.walsh(wires[n-1])==tuple(64*t for t in tuple(2*t for t in a)+b),'rotation')
            for st in states.values():st.append(a,b,v)
            if n not in fx.STOPS: continue
            for draw,T,g,u,r in fx.queries(f,n):
                if g==0:
                    proj={j:s.project(T,u,r) for j,s in states.items()}
                    scores0=[le.dot(a,u) for a,b,v in rows[:n]]
                    rawres=[le.dot(b,r) for a,b,v in rows[:n]]
                    for m in states:
                        need(proj[m][2:]==(sum(rawres),le.n2(rawres)),'gram')
                x=fx.request(u,r,g)
                dots=[le.dot(x,k) for k in wires[:n]]
                scores=[t//64 for t in dots]
                need(all(w==64*(8*t+g*b) for w,t,b in zip(dots,scores0,rawres)),'ambient scores')
                oracle=dense.prepare(scores,val[:n])
                methods=full(packs[:n],scores)
                for m,st in states.items():
                    choices,packed,bits,tightened=st.read(proj[m],T,g)
                    c=le.poly_data[T,m][0]
                    # Direct evaluation only in the validation harness.
                    order=[le.evalp(c,t,32)*(768+g*g+3*g*y) for t,y in zip(scores0,rawres)]
                    need(min(order)>0 and packed==le.dot(packs[:n],order),'incorrect sketch')
                    if m==4:
                        methods.update(choices)
                        need(not choices['affine'][0] or choices['gram'][0],'lost nested pass')
                        changed=tightened
                    else:methods['gram'+str(m)]=choices['gram']
                counts=Counter({'calls':1,'gram_tighter':int(changed)})
                detail={}
                for name,(ok,z) in methods.items():
                    counts[name+'_eligible']+=1
                    need(isbf(z),'cast')
                    live=oracle.check(z)
                    need(live!=0,'inconclusive comparison')
                    counts[name]+=int(ok)
                    if ok and live!=1:
                        need(name=='unsafe','invalid certificate '+name)
                        counts['ignored_error_false']+=1
                    if not ok and live==1:counts[name+'_accurate_deferred']+=1
                    rec_z=''.join(map(bfhex,z))
                    detail[name]=[int(ok),live,oracle.radius(z),rec_z]
                for name in ('projected','affine','gram','gram3','gram5'):
                    if methods[name][0]:
                        err=detail[name][2] or 0
                        counts[name+'_nonzero_pass']+=int(err>0)
                counts['either4']=int(methods['projected'][0] or methods['gram'][0])
                counts['any_degree']=int(any(methods[k][0] for k in ('gram','gram3','gram5','projected')))
                counts['full_and_gram']=int(methods['gram'][0] and methods.get('full4',[False])[0])
                counts['gram_inside_full']=int(methods['gram'][0] and 'full4' in methods)
                if g==0:
                    need(methods['gram']==methods['projected'] and methods['gram'][1]==methods['full4'][1],'zero residual')
                for k in ('overall',family,'g'+str(g),'T'+str(T),'n'+str(n),family+'-g'+str(g)):
                    bump(k,counts)
                rec.write(json.dumps([family,n,draw,T,g,max(map(abs,scores)),detail],
                                   sort_keys=True,separators=(',',':'))+'\n')
    rec.close()
    need(report['overall']['calls']==864,'case count')
    out=dict(fixture_sha256=fx.protocol()['latent_inputs_sha256'],results=report,
         receipt_sha256=hashlib.sha256((dest/'receipts.jsonl').read_bytes()).hexdigest(),
         unexpected_false_certificates=0)
    (dest/'results.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print('PASS',out['receipt_sha256'])

if __name__=='__main__':run(Path(sys.argv[1]))
