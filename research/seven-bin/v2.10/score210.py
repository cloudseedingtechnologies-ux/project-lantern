"""Independent word, input, margin, division trace and slack replay."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from truth210 import *
from score import interval
from collections import Counter,defaultdict
from math import factorial
@lru_cache(None)
def bracket(m):
    # Direct 2600-bit enclosure of exp(m/2^149), no scale-and-square.
    scale=1<<2600
    a=b=l=h=scale
    for i in range(1,421):
        z=i<<149
        a=a*m//z;b=-((-b*m)//z)
        l+=a;h+=b
    require(factorial(421)>2*scale,'tail')
    return l,h+int(m!=0)
@lru_cache(None)
def table(arm,t,rom):
    m=abs(t)
    short=Log()
    if tiny(arm,t):
        W=[sum((factorial(13)//factorial(i))*(m*j)**i<<(149*(13-i)) for i in range(14)) for j in range(7)]
        K=2*factorial(13)
        for j in reversed(range(7)):
            short((W[1]>>(288*j))%(K<<288),K)
        L=[u<<32 for u in W]
        x,b,e,Werr=W[1]//K,1936,2,1<<33
    elif arm=='wide':
        L=algo.weights(t,rom);x,b,e,Werr=L[1],2240,1<<44,1<<55
    else:
        L=p.weights(t,rom);x,b,e,Werr=L[1],1936,1<<34,1<<45
    if not t:e=0
    lo,hi=bracket(m)
    require(x<<(2600-b)<=lo<=hi<=(x+e)<<(2600-b),'interval cover')
    for j in range(1,7):
        require(L[j]<<2600*j<=lo**j*L[0]<=hi**j*L[0]<=(L[j]+Werr)<<2600*j,'power cover')
    return L,x,b,e,short.record()
def mag(i):
    # Only exterior check neighbors are outside the input decoder range.
    if abs(i)==0x3f81:return (129<<126)*(1 if i>0 else -1)
    return reader._decode(abs(i)|(32768 if i<0 else 0))
def lanes(d,n,t,w,L,threshold):
    den=sum(a*b for a,b in zip(L,d))
    short=0;tie=0;stream=Log()
    for i,(word,c) in enumerate(zip(w,n,strict=True)):
        v=sum(a*b for a,b in zip(L,c))
        require(word==reader._round(v,den),'nearest on stored dyadics')
        stream(abs(v),den<<max(0,(abs(v)//den).bit_length()-8))
        k=word if word<32768 else 32768-word
        z=mag(k)
        a=z+mag(k-1);b=z+mag(k+1)
        left,right=2*v-den*a,den*b-2*v
        require(min(left,right)>=0,'cell')
        if min(left,right)==0:
            require(k%2==0,'even ties')
        s=a if left<=right else b
        identity=all(2*u==s*h for u,h in zip(c,d))
        if (not t and min(left,right)==0) or identity:tie|=1<<i
        if t and min(left,right)<=threshold and not identity:short|=1<<i
    return short,tie,stream.record()
def bucket(t):
    return next(name for cap,name in [(0,'zero'),(16,'1-16'),(32,'17-32'),(321,'33-321'),(1<<149,'322+') ] if abs(t)<=cap)
def score(out):
    checkfreeze();images=roms();records=[];trans=Counter();meta=Counter()
    oriented=set();banks=set();seen=set();groups=defaultdict(list)
    with (out/'truth.jsonl').open()as tr:
        for row,g in zip(calls(out),tr,strict=True):
            key,token,fam,label,t,r,shared,d,n,obs=row
            u,z,y,prec,proof=json.loads(g);require(u==key and not shared and key not in seen,'request')
            seen.add(key);oriented.add(token);banks.add(sha(code([d,n])))
            near=unpack(z);vtrue=proof[z][2]
            ties=None
            for a in arms:
                ans,legacy,flag,strict,lo,hi,main,short=obs[a]
                ok,p2,f=proof[ans]
                w=unpack(ans);L,x,b,e,small=table(a,t,images[a])
                bad,tie,events=lanes(d,n,t,w,L,1<<(351 if a=='wide' else 342))
                miss=sum((u!=v)<<i for i,(u,v)in enumerate(zip(w,near,strict=True)))
                if ties is None:ties=tie
                require(ties==tie and not miss&tie,'true tie')
                require(short==small and main==events,'division log')
                require(interval(f,x,b,e,160)==(lo,hi),'unbounded shift comparison')
                require(flag==(not bad) and not (miss&~bad),'rounding certificate')
                require(legacy==('YES' if lo>=0 else 'NO' if flag and hi<0 else 'HOLD') and strict==(legacy if flag else 'HOLD'),'vote')
                require((legacy!='YES'or ok)and(legacy!='NO'or not y)and(hi>=0 or not ok),'threshold')
                if a=='wide' and abs(t)<=32:require(flag,'small theorem')
                route='short' if short[0] else 'wide' if a=='wide' else 'normal'
                prod,add={'normal':(3799,3832),'wide':(3830,3853),'short':(3776,3769)}[route]
                stats=dict(calls=1,feasible=y,infeasible=1-y,nearest_proved=flag,nearest_match=int(not miss),
                 wrong_vectors=int(bool(miss)),unproved_but_correct=int(not bad==0 and not miss),
                 unproved_words=bad.bit_count(),wrong_words=miss.bit_count(),tie_words=tie.bit_count(),
                 tie_calls=int(bool(tie)),exact_boundary=int(not (sum(vtrue) if t==0 else any(vtrue))),
                 proposal_accurate=ok,accuracy_only_yes=int(legacy=='YES'),uncertain_yes=int(legacy=='YES' and not flag),
                 wrong_yes=int(legacy=='YES' and bool(miss)),yes=int(strict=='YES'),no=int(strict=='NO'),hold=int(strict=='HOLD'),
                 needs_rounding=int(not flag),needs_sign_only=int(flag and strict=='HOLD'),open_sign=int(lo<0<=hi),
                 feasible_hold=int(strict=='HOLD' and y),infeasible_hold=int(strict=='HOLD' and not y),
                 normal_div=main[0],extra_div=short[0],total_div=main[0]+short[0],short_calls=int(bool(short[0])),
                 max_main_num=main[1],max_main_den=main[2],max_extra_num=short[1],max_extra_den=short[2],
                 products=prod,adds=add,max_taylor=prec,max_euler=p2)
                for typ,val in [('all','all'),('family',fam),('tick',bucket(t))]:groups[typ,val,a].append(stats)
                records.append(dict(id=key,label=label,family=fam,tick=t,arm=a,route=route,strict=strict,accuracy_gate=legacy,nearest_hex=z,proposal_hex=ans,
                 unknown_mask='%016x'%bad,wrong_mask='%016x'%miss,exact_tie_mask='%016x'%tie,**stats))
            for a in arms[:-1]:
                trans[a,obs[a][3],obs['wide'][3]]+=1
    def save(name,it):
        with (out/name).open('x')as dest:
            writer=csv.DictWriter(dest,fieldnames=it[0].keys(),lineterminator='\n')
            writer.writeheader();writer.writerows(it)
    save('Lantern_v2_10_Decisions.csv',records)
    counts=[]
    for (typ,v,a),ls in groups.items():
        counts.append(dict(group=typ,value=v,arm=a,**{k:(max if k.startswith('max_') else sum)(r[k]for r in ls)for k in ls[0]}))
    save('Lantern_v2_10_Results.csv',counts)
    save('transitions.csv',[dict(baseline=a,old=b,wide=c,calls=k) for (a,b,c),k in sorted(trans.items())])
    print('inputs/oriented/banks',len(seen),len(oriented),len(banks),'arm rows',len(records))
    require(len(seen)==len(oriented)==1632,'size')
if __name__=='__main__':score(Path(sys.argv[1]))
