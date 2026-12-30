"""Scoring, including independent reconstruction of unscaled argument and tangent."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from oracle211 import *
from comparison import prefix,widecheck,audit,mag,interval,writecsv
from math import factorial
from collections import Counter,defaultdict
from fractions import Fraction
@lru_cache(None)
def grid(m):
    K,P=(22,2472)if m<=1<<34 else (27,2394)
    A=1<<149
    def cf(i):
        # No table access. Direct integer arithmetic.
        bits=2240-35*i
        return ((1<<bits)//factorial(i))<<(P-bits)
    x=cf(K)
    for i in reversed(range(K)):x=cf(i)+x*m//A
    # True e^(m/A) between degree-33 sum and that sum plus twice the leading tail.
    den=factorial(34)*A**34
    n=sum((factorial(34)//factorial(i))*m**i*A**(34-i)for i in range(34))
    require(x*den<=(n<<P)<=((n+2*m**34)<<P)<=(x+2)*den,'grid not enclosed')
    return x,P
def coef(f,c,d,sign,gap,den):
    if (gap+(1<<296))<<32>=den:return 0
    # Verify in a different basis by evaluating 13 rational points.
    def ev(poly,t):return sum(v*t**j for j,v in enumerate(poly))
    vals=[]
    for t in range(1,14):
        h,u,v=ev(f,t),ev(c,t),ev(d,t)
        if u:vals.append((Fraction(u,v),Fraction(h,u*v)))
        elif h:return 0
    if len(set(x for x,y in vals))<2:return 0
    x,y=vals[0];q,r=next((q,r) for q,r in vals if q!=x)
    b=(y-r)/(x-q);a=y-b*x
    if abs(b)>=abs(a)*(1<<32)or any(a+b*k!=v for k,v in vals):return 0
    return sign if a>0 else -sign
def dot(c,d):return sum(a*b for a,b in zip(c,d))
def independent(t,d,n,z,zoom,item,f,wbad):
    out,dec,cert,lo,hi,flip,pick,sq,active,cf,tan,x,prec,main,extra=item
    require(out==zoom[0] and cert==zoom[2] and [flip,pick,sq,active]==zoom[5:9] and main==zoom[-2] and extra==Log().record(),'unaltered rounding')
    if not t or abs(t)>1<<60:
        require((lo,hi)==tuple(zoom[3:5])and not any([cf,tan,x,prec]),'nonselected')
        return
    require((x,prec)==grid(abs(t)) and (lo,hi)==interval(f,x,prec,2,160),'grid reproduction')
    W,G,B,_,_=prefix(abs(t),abs(t)<=1<<34)
    H=[v>>B for v in W];den=dot(d,H)
    # Rebuild half-unit center explicitly, without packing.
    centers=[];moving=False;iv=0
    for i,c in enumerate(n):
        num=dot(c,H);z0=reader._round(num,den)
        k=z0 if z0<32768 else 32768-z0
        gap,edge=min((abs(2*num-s*den),s) for s in (mag(k)+mag(k-1),mag(k)+mag(k+1)))
        line=[2*a-edge*b for a,b in zip(c,d)]
        if (edge%2) and 2*gap<=den:
            centers.append(edge);moving|=any(line)
        else:centers.append(2*z[i])
        if i==pick and cert:
            s=1 if dot(line,W)>0 else -1
            iv=coef(f,line,d,s,gap,den)
    require(iv==cf,'cofactor')
    r=[a-2*b for a,b in zip(centers,z)]
    A=dot(centers,centers)-100*dot(r,r)
    h=[a-100*b for a,b in zip(centers,r)]
    partial=[dot(h,[2*u-m*v for u,m in zip(col,centers)]) for col,v in zip(zip(*n),d)]
    require(tan==int(bool(cert and A==0 and max(partial)<=0 and (moving or min(partial)<0))),'tangent')
def classify(n,l,h,sq,cf,tan):
    if not n:return 'HOLD'
    pos=l>=0 or cf>0;neg=h<0 or sq or cf<0 or tan
    require(not(pos and neg),'sign conflict')
    return 'YES' if pos else 'NO' if neg else 'HOLD'
def process(out):
    check('PRESEED','DRAW')
    rows=[];counts=defaultdict(list);tr=Counter()
    seen=set();tokens=set();banks=set();labels=set()
    rom=roms()['wide'];nc=0
    with (out/'truth.jsonl').open()as oracle:
        for row,line in zip(pairs(out),oracle,strict=True):
            key,h,fam,label,t,r,shared,prev,d,n,wide,zoom,new=row
            k,z,y,p1,proof=json.loads(line);require(k==key,'truth order')
            nc+=1;seen.add(k);tokens.add(h);banks.add(sha(code([d,n])));labels.add((fam,label))
            truth=unpack(z)
            bad,tie=widecheck(wide,proof,t,d,n,rom)
            small=0<abs(t)<=1<<60
            route,zbad=audit(zoom,wide,t,d,n,proof[zoom[0]][2],abs(t)<=1<<34)
            if zbad is None:zbad=bad
            independent(t,d,n,reader._vector(unpack(new[0])),zoom,new,proof[new[0]][2],bad)
            b=new
            vv=[classify(b[2],b[3],b[4],b[7],b[9] if m else 0,b[10] if m==2 else 0)for m in range(3)]
            require(vv==b[1],'voting rules')
            seenarms={'Wide':(wide[0],wide[3],wide[2],bad,*wide[-2:],wide[4],wide[5]),'Zoom':(zoom[0],zoom[1],zoom[2],zbad,*zoom[-2:],zoom[3],zoom[4])}
            for nm,v in zip(('Grid','Factor','Tangent'),vv):seenarms[nm]=(b[0],v,b[2],zbad,*b[-2:],b[3],b[4])
            for nm,(w,v,cert,unknown,main,extra,l,u)in seenarms.items():
                ok,p2,poly=proof[w]
                err=sum((a!=b)<<i for i,(a,b) in enumerate(zip(unpack(w),truth,strict=True)))
                require(cert==(not unknown) and not err&~unknown and not err&tie,'nearest')
                require((not ok or u>=0)and(ok or l<0)and(v=='HOLD'or cert and ((v=='YES')==y)),'vote')
                require(main[0]==64 and extra[0]==int(nm=='Zoom' and small),'budget')
                ev=dict(requests=1,feasible=y,impossible=1-y,yes=int(v=='YES'),no=int(v=='NO'),hold=int(v=='HOLD'),
                 nearest=cert,unproved_words=unknown.bit_count(),wrong_proposals=int(bool(err)),wrong_words=err.bit_count(),ties=tie.bit_count(),
                 threshold=int(not(sum(proof[z][2])if t==0 else any(proof[z][2]))),feasible_hold=int(y and v=='HOLD'),
                 sign_hold=int(cert and v=='HOLD'),unknown_round=int(not cert),proposed_accurate=ok,
                 main_div=main[0],extra_div=extra[0],total_div=main[0]+extra[0],max_num=main[1],max_den=main[2],max_extra_num=extra[1],max_extra_den=extra[2],
                 overlap=shared,prior_bank_tick=prev,max_direct_bits=p1,max_euler_bits=p2)
                for k in ('all','family/'+fam,'path/'+route):counts[k,nm].append(ev)
                rows.append(dict(key=key,label=label,family=fam,tick=t,arm=nm,decision=v,proposal=w,reference=z,
                    missing='%016x'%unknown,wrong='%016x'%err,tie_mask='%016x'%tie,**ev))
            for nm in ('Wide','Zoom','Grid','Factor'):tr[nm,seenarms[nm][1],vv[2]]+=1
    writecsv(out/'details.csv',rows)
    writecsv(out/'Lantern_v2_11_Results.csv',[dict(group=g,method=a,**{k:(max if k.startswith('max_')else sum)(r[k]for r in ls)for k in ls[0]})for (g,a),ls in counts.items()])
    writecsv(out/'changes.csv',[dict(baseline=a,previous=b,final=c,count=y)for(a,b,c),y in sorted(tr.items())])
    print('total, unique, oriented tick, banks, labels',nc,len(seen),len(tokens),len(banks),len(labels),flush=True)
if __name__=='__main__':process(Path(sys.argv[1]))
