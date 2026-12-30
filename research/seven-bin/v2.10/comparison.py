"""Offline confirmation. Derive both split scales independently, recompute all
division receipts, decisions, tie/flip masks and proportional squares."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score210 import *
from posttruth import pairs
from fractions import Fraction
@lru_cache(None)
def prefix(m,zoom):
    require(0<m<=1<<60,'prefix')
    K,G,B=(22,2448,280) if zoom else (27,2366,224)
    A=1<<149;F=factorial(K);J=F<<G;u=6*m
    require((2*u**(K+1)<<G)*(1<<12)<(K+1)*A**(K+1),'tail 1/4096')
    require(u*4097<A,'shift')
    weights=[]
    for j in range(7):
        # Build the recurrence back from coefficient 1/K!.
        w=1<<G
        for k in range(K-1,-1,-1):
            v=w*j*m
            require(v.bit_length()<=2559,'lane')
            w=(v//A)+J//factorial(k)
        weights.append(w)
    for j,w in enumerate(weights):
        # Direct rational exponential series, independent of all policy rounding.
        den=factorial(33)*A**33
        v=sum(factorial(33)//factorial(i)*(j*m)**i*A**(33-i) for i in range(34))
        upper=v*34*A+2*(j*m)**34
        require(w*den<=J*v and 8*J*upper<=(8*w+9)*den*34*A,'weight')
        if j==1:l,h=v*34*A,upper
    log=Log();x=log(weights[1],F)[0]
    require(x*den*34*A<=l<<G<=h<<G<=(x+2)*den*34*A,'grid')
    return weights,G,B,x,log.record()
def proportional(f,c):
    # Alternative reconstruction of the entire square by evaluation at 13 points.
    def dot(v,x):return sum(a*x**i for i,a in enumerate(v))
    ratios=set()
    for x in range(-6,7):
        a,b=dot(f,x),dot(c,x)
        if b:ratios.add(Fraction(a,b*b))
        elif a:return False
    return len(ratios)==1 and min(ratios)<0
def widecheck(wide,proof,t,d,n,rom):
    z,legacy,nr,s,lo,hi,main,short=wide
    L,x,b,e,sm=table('wide',t,rom)
    bad,ties,events=lanes(d,n,t,unpack(z),L,1<<351)
    require(nr==int(not bad) and main==events and short==sm,'wide mask')
    require(interval(proof[z][2],x,b,e,160)==(lo,hi),'wide interval')
    require(legacy==('YES' if lo>=0 else 'NO' if nr and hi<0 else 'HOLD') and s==(legacy if nr else 'HOLD'),'wide vote')
    return bad,ties
def audit(item,wide,t,d,n,f,zoom):
    z,v,nr,lo,hi,flips,pick,sq,active,main,extra=item
    if t==0 or abs(t)>1<<60:
        a,_,b,c,l,h,m,x=wide
        require(item==[a,c,b,l,h,0,-1,0,0,m,x],'common route')
        return 'wide',None
    W,G,B,x,small=prefix(abs(t),zoom)
    H=[u>>B for u in W];D=sum(u*v for u,v in zip(d,H));stream=Log();gate=1<<296
    out=[];fp=ac=bad=0;choices=[]
    for j,c in enumerate(n):
        N=sum(v*u for v,u in zip(c,H))
        raw=reader._round(N,D);k=raw if raw<32768 else 32768-raw
        stream(abs(N),D<<max(0,(abs(N)//D).bit_length()-8))
        gap,side,s=min((abs(2*N-D*(mag(k)+mag(k+e))),e,mag(k)+mag(k+e))for e in [-1,1])
        poly=tuple(2*b-a*s for a,b in zip(d,c))
        if any(poly):
            choices.append((gap,j,poly))
            if gap<=gate:
                ac|=1<<j
                slack=sum(u*v for u,v in zip(poly,W)) # unrestricted precision
                if abs(slack)<=gate:bad|=1<<j
                elif slack*side>0:
                    k+=side;fp|=1<<j
        out.append(k if k>=0 else 32768-k)
    require(main==stream.record() and extra==small,'division log')
    require(z==pack(out) and (not bad)==nr and fp==flips and ac==active,'split mask')
    require(pick==(min(choices)[1] if choices else -1),'selection')
    require(interval(f,x,G,2,160)==(lo,hi),'interval')
    prop=bool(choices) and bool(nr) and proportional(f,min(choices)[2])
    require(sq==prop and v==('HOLD' if bad else 'YES' if lo>=0 else 'NO' if hi<0 or prop else 'HOLD'),'square and sign')
    return ('zoom22' if zoom else 'split27'),bad
def writecsv(path,items):
    with path.open('x')as dest:
        f=csv.DictWriter(dest,fieldnames=items[0].keys(),lineterminator='\n');f.writeheader();f.writerows(items)
def analyze(top):
    records=[];stats=defaultdict(list);seen=set();banks=set();oriented=set();cross=Counter()
    for draw in [1,2,3]:
        path=top/('zoom'+str(draw));tr=top/['run1','confirm','zoom3'][draw-1]/'truth.jsonl'
        if draw<3:
            alt=top/['dev','confirm'][draw-1]
            for (k,_,_,_,_,_,_,_,_,item,control),line in zip(pairs(alt,draw),(path/'base.jsonl').read_text().splitlines(),strict=True):
                require(json.loads(line)==[k,item],'baseline')
            require((path/'input.jsonl').read_bytes()==(alt/'input.jsonl').read_bytes(),'same input')
        with tr.open()as ref,(path/'base.jsonl').open()as bf:
            for row,g,base in zip(pairs(path,draw+2),ref,bf,strict=True):
                key,token,fam,label,t,r,shared,d,n,zoom,wide=row
                bkey,split=json.loads(base);k,z,y,prec,proof=json.loads(g)
                require(k==key==bkey and not shared and key not in seen,'key')
                seen.add(key);banks.add(sha(code([d,n])));oriented.add(token)
                wbad,ties=widecheck(wide,proof,t,d,n,(root/'evidence/wide.bin').read_bytes())
                wz,_,wn,wv,wl,wh,m,x=wide
                control=[wz,wv,wn,wl,wh,0,-1,0,0,m,x]
                for arm,item in [('wide',control),('split',split),('zoom',zoom)]:
                    a,v,nr,lo,hi,flip,pick,sq,active,main,extra=item
                    if a not in proof:
                        wr,yr,good,bits,poly=reader.check(t,r,unpack(a))
                        require(pack(wr)==z and yr==y,'secondary');proof[a]=[int(good),bits,poly]
                    ok,p2,f=proof[a]
                    route,bad=('wide',wbad) if arm=='wide' else audit(item,wide,t,d,n,f,arm=='zoom' and abs(t)<=1<<34)
                    if bad is None:bad=wbad
                    wrong=sum((u!=v)<<i for i,(u,v) in enumerate(zip(unpack(z),unpack(a),strict=True)))
                    require(not wrong&~bad and not wrong&ties and nr==(not bad),'round')
                    require((v!='YES' or ok and nr and y)and(v!='NO'or not y and nr)and(hi>=0 or not ok)and(lo<0 or ok),'false verdict')
                    require(not (wv!=v and wv!='HOLD' and v!='HOLD'),'conflict')
                    m=dict(calls=1,feasible=y,impossible=1-y,yes=int(v=='YES'),no=int(v=='NO'),holds=int(v=='HOLD'),
                     proved=nr,wrong_proposals=int(bool(wrong)),wrong_words=wrong.bit_count(),unproved_words=bad.bit_count(),
                     feasible_hold=int(y and v=='HOLD'),sign_only_hold=int(nr and v=='HOLD'),
                     exact_ties=ties.bit_count(),boundary=int(not(sum(proof[z][2])if not t else any(proof[z][2]))),
                     flipped_words=flip.bit_count(),flipped_calls=int(flip!=0),low_words=active.bit_count(),
                     square=sq,square_needed=int(sq and hi>=0),gain_yes=int(v=='YES' and wv=='HOLD'),
                     gain_no=int(v=='NO' and wv=='HOLD'),lost_wide=int(v=='HOLD' and wv!='HOLD'),
                     calls22=int(route=='zoom22'),calls27=int(route=='split27'),main_div=main[0],extra_div=extra[0],
                     all_div=main[0]+extra[0],max_main_num=main[1],max_main_den=main[2],max_extra_num=extra[1],max_extra_den=extra[2],
                     max_direct=prec,max_euler=p2)
                    for group in ('all',fam,route+'_path'):stats[draw,arm,group].append(m)
                    records.append(dict(draw=draw,arm=arm,id=key,label=label,tick=t,route=route,strict=v,
                     nearest_hex=z,proposal_hex=a,flipped_mask='%016x'%flip,unproved_mask='%016x'%bad,**m))
        print('checked',draw,len(seen),len(banks),len(oriented),flush=True)
    require(len(seen)==4896,'count')
    writecsv(top/'Lantern_v2_10_Confirmation.csv',[dict(draw=d,arm=a,group=g,**{k:(max if k.startswith('max_')else sum)(r[k]for r in ls)for k in ls[0]})for (d,a,g),ls in stats.items()])
    writecsv(top/'confirmation_details.csv',records)
if __name__=='__main__':analyze(Path(sys.argv[1]))
