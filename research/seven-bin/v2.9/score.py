"""Offline only. Two separate references and an independent unbounded arithmetic replay."""
from pathlib import Path
import sys,math,itertools
from functools import lru_cache
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from raw_trial import *
from second import reader
from parent.ref import full
arms=('atlas','prefix','low','low_shift','wide','shift')
@lru_cache(maxsize=512)
def bracket(t):
    # Independent unscaled direct Taylor bounds at 2048 fractional bits.
    p=2048;S=1<<p
    if not t:return S,S
    a=b=lo=hi=S
    for i in range(1,361):
        den=i<<149
        a=(a*t)//den;b=-((-b*t)//den)
        lo+=a;hi+=b
    guard(2*S<math.factorial(361),'tail')
    return lo,hi+1
def verifyweights(L,T,p,eps):
    l,h=bracket(abs(T))
    a=b=1
    for j,x in enumerate(L):
        if j:
            a=a*l;b=b*h
            guard((x<<(2048*j-p))<=a<=b<=((x+eps)<<(2048*j-p)),'enclosure')
        else:guard(x==1<<p,'zeroth')
def interval(f,x,p,err,b):
    # Unbounded binomial shift, then signed interval multiplication via all four products.
    a=x>>(p-b) if b else 0
    l=x-(a<<(p-b));h=l+err
    v=list(f) if not b else [sum((f[i]*math.comb(i,j)*a**(i-j))<<(b*(12-i)) for i in range(j,13))for j in range(13)]
    lo=hi=v[-1]
    for k in range(11,-1,-1):
        prod=(lo*l,hi*l,lo*h,hi*h)
        lo=v[k]+(min(prod)>>(p-b));hi=v[k]-((-max(prod))>>(p-b))
    return lo,hi
def sign(f,t):
    if not t:
        r=sum(f)
        return 'ZERO' if r==0 else 'NEG' if r<0 else 'POS'
    if not any(f):return 'ZERO'
    p=192
    while True:
        a,b=reader._exp_bounds(abs(t),p)
        l,h=reader._range(f,(a,b,p))
        if l>0:return 'POS'
        if h<0:return 'NEG'
        p*=2
def score(dst):
    for line in (root/'evidence/RAW').read_text().splitlines():
        s,n=line.split('  ');guard(sha((dst/n).read_bytes())==s,'frozen raw')
    _,rom28,rom=engines();seen=set();outcomes=[]
    with (dst/'inputs.jsonl').open('rb')as a,(dst/'raw.jsonl').open('rb')as b:
        for line,resp in zip(a,b,strict=True):
            key,family,label,T,r,oriented,prior=json.loads(line)
            k,d=json.loads(resp)
            guard(k==key==sha(panel.canonical(T,r)) and k not in seen and not prior,'binding')
            seen.add(k)
            u,v=reader._bins(T,r)
            guard(sha(encode([abs(T),u,v]))==oriented,'oriented')
            truth,feasible,fp=full.solve(r,T)
            readings={}
            rec=dict(label=label,family=family,key=k,T=T,tokens=sum(i[3]for i in r),feasible=int(feasible),full_bits=fp,nearest=pack(truth))
            W=policy.weights(T,rom);L=final_arm.lower_from_image(T,rom28)
            verifyweights(W,T,1936,1<<46)
            verifyweights(L,T,963,1<<32)
            for arm in arms:
                row=d[arm];z=row[0]
                if z not in readings:
                    r0,r1,r2,r3,f=reader.check(T,r,unpack(z))
                    guard(r0==truth and r1==feasible,'two readers')
                    actual=sign(f,T)
                    guard(r2==(actual!='NEG'),'readback')
                    readings[z]=r2,r3,f,actual
                good,bits,f,actual=readings[z]
                same=z==rec['nearest']
                if arm in arms[:2]:
                    verdict='YES' if row[1] else 'HOLD'
                else:
                    _,verdict,claim,n,l,h,hf=row
                    guard(hf==sha(encode(f)) and (claim=='OPEN' or claim==actual),'sign')
                    guard(not n or same,'midpoint proof')
                    wide=arm in arms[-2:];p=1936 if wide else 963
                    b0=160 if arm in ('low_shift','shift') else 0
                    v0=W if wide else L
                    err=(1<<(34 if wide else 32)) if T else 0
                    guard((l,h)==interval(f,v0[1],p,err,b0),'bound replay')
                    guard(verdict==('YES' if l>=0 else 'NO' if h<0 and n else 'HOLD'),'verdict')
                    rec[arm+'_sign']=claim
                    rec[arm+'_nearest_proven']=n
                rec[arm]=verdict
                rec[arm+'_same']=int(same)
                rec[arm+'_accurate']=int(good)
                rec[arm+'_true_sign']=actual
                rec[arm+'_error']=int((verdict=='YES' and not good)or(verdict=='NO'and feasible))
                if arm=='shift':rec['reader_bits']=bits
            outcomes.append(rec)
            if len(seen)%400==0:print('scored',len(seen),flush=True)
    with (dst/'decisions.csv').open('x')as file:
        w=csv.DictWriter(file,fieldnames=list(rec),lineterminator='\n');w.writeheader();w.writerows(outcomes)
    tabulate(outcomes,dst)
def tabulate(rows,dst):
    with (dst/'results.csv').open('x')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('panel method n feasible certified proven_no held held_feasible held_infeasible false_yes false_no same_words_as_nearest'.split())
        for panel_name in ['all']+list(dict.fromkeys(r['family']for r in rows)):
            sub=[r for r in rows if panel_name in ('all',r['family'])]
            for arm in arms:
                w.writerow([panel_name,arm,len(sub),sum(r['feasible']for r in sub),*[sum(r[arm]==y for r in sub)for y in ['YES','NO','HOLD']],*[sum(r[arm]=='HOLD' and r['feasible']==i for r in sub)for i in [1,0]],*[sum(r[arm]==y and r[arm+'_error']for r in sub)for y in ['YES','NO']],sum(r[arm+'_same']for r in sub)])
    state={}
    for arm in arms:
        state[arm]=dict(true_signs=dict(Counter(r[arm+'_true_sign']for r in rows)),primary_overlap=dict(Counter(r[arm]+'_'+r['shift'] for r in rows)),max_bits=max(r['reader_bits']for r in rows))
    state['paired_signs']=dict(Counter(' '.join(r[a+'_sign'] for a in arms[2:])for r in rows))
    state['priorOverlap']=0;state['unique_physical']=len(rows)
    state['peak_ref_bits']={k:max(r[k]for r in rows)for k in ['reader_bits','full_bits']}
    state['max_tokens']=max(r['tokens']for r in rows)
    state['nearest_multiple']=dict(Counter((r['label'] and str(r['low_shift_same'])+str(r['shift_same']))for r in rows))
    (dst/'stats.json').write_text(json.dumps(state,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':score(Path(sys.argv[1]).resolve())
