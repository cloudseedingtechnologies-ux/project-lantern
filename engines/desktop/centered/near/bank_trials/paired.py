"""Fixed-skeleton opposite-sign physical stress. Same exponents, slopes, counts, nearest and query."""
from pathlib import Path
import argparse,os,sys,json
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from physical import read,bank,need,schedule,Log,config,sha,js,route,order
from spot import evidence,weights,interval
from generators import one
from pencil import Q,prod,canon,ss,specialize,order as contact_order,moment
from lift import shape40,orthogonal
TICKS=(1,2,3,7,21,63,112,113,126,127,128,255,511,1023,2001,3823,4095,4096,4097,4175,4176,4177,4178,5457,5459,65535,65537)
def shape38():
    m=[]
    for j in range(13):
        recip=[Q(1,j-v)for v in range(13)if v!=j]
        c=-3*sum(recip);d=3*sum(x*x for x in recip)
        m.append([prod(recip)**3*u for u in (c*c+d,2*c,1)])
    ans=canon(m)
    need(contact_order(ans)==38 and moment(ans,38)>0,'order 38')
    return ans
def skeleton(f):
    H=[1<<150]*7
    R=[100*x+2*y for x,y in zip(ss(H),f)]
    G=orthogonal(R)
    N=[[100*h+x for h,x in zip(H,G[0])]]+G[1:]
    D=[99*h for h in H]
    out=[]
    for j,(d,*col) in enumerate(zip(D,*N)):
        need(max(map(abs,col))<1<<278,'lane')
        left=d
        # Charge exactly 278 physical bit-position tokens per slope even for all-zero words.
        for b in range(278):
            h=max(0,b-133)
            w=one(b-h)
            out.append([h-144,j,[(w|(32768 if x<0 else 0))if abs(x)>>b&1 else 0 for x in col],1])
            left-=1<<h
        need(left>0,'mass')
        for h in range(144):
            if left>>h&1:out.append([h-144,j,[0]*64,1])
        out.append([0,j,[0]*64,left>>144])
    need(sum(r[-1] for r in out)==47264,'skeleton size')
    return out,D,N
def bound(t,bank,F):
    d,*n=zip(*bank)
    c=[sum(v)for v in zip(*(ss(row)for row in n))]
    L,H=interval(c,t)
    l,h=interval(F,t)
    sign=1 if h<0 else -1 if l>0 else 0
    need(sign and 0<L<=H and max(abs(l),abs(h))*4<3*L,'narrow margin')
    small,large=sorted([abs(l),abs(h)])
    # delta = |eta - 1/10|. Ratio |F|/||N||^2 = 20 delta + 100 sign delta^2.
    # delta < 1/20 since the ratio is less than 3/4.
    def below(e):
        return large<<(2*e)<L*((20<<e)+sign*100)
    def above(e):
        return small<<(2*e)>H*((20<<e)+sign*100)
    E=H.bit_length()-large.bit_length()+4
    exponent=[e for e in range(E-3,E+4)if below(e) and above(e+1)]
    need(len(exponent)==1,'gap')
    return sign,exponent[0]
def checks(o):
    rd,stream,ref,img,tab=read(o.base,o.intervals)
    import series
    slots,_,coverage=schedule(rd,tab)
    W,Q3=shape40(),shape38()
    cases=[];counts={};moves=Counter();hist=Counter();digest=Log(o.rows)
    for t in TICKS:
        a,k=route(t)
        right=specialize(W,a,k)
        perturb=specialize(Q3,a,k)
        bucket='covered' if t in slots else 'outside'
        record={'T':t,'group':bucket,'a':a,'k':k,'order':order(a)[1],
                'main_bits':max(map(abs,right)).bit_length(),'perturb_bits':max(map(abs,perturb)).bit_length()}
        widths=[]
        for extra in (False,True):
            h=[x+int(extra)*y for x,y in zip(right,perturb)]
            rows,D,N=skeleton(h)
            F=tuple(-198*x for x in h)
            need(ref.residual_margin(N,D,(1,)+(0,)*63)==F,'margin identity')
            first=bank(rows,stream,ref)
            need(first==tuple(zip(D,*N)),'packed exact bank')
            s,e=bound(t,first,F)
            want='NO' if extra else 'YES'
            need(s==2*int(extra)-1,'signed gap')
            record[want+'_gap_exponent']=e
            widths.append(sha(js([(r[0],r[1],r[3])for r in rows])))
            for sign in (1,-1):
                u=sign*t
                raw=rows if sign>0 else [[e,6-j,w,c]for e,j,w,c in rows]
                b=first if sign>0 else bank(raw,stream,ref)
                need((b if u>0 else b[::-1])==first,'orientation')
                truth=ref.solve(b,u)
                need(truth['words']==[1]+[0]*63 and truth['feasible']!=extra and not truth['equality'],'reference')
                z=rd.decide(b,u,img)
                evidence(b,u,z,truth,ref)
                need(z[1]==want and z[3] and z[6]==F,'centered vote')
                wide=rd.wide.decide(b,u,img[:651])
                original=series.decide(b,u,img)
                codes={}
                for label,result in [('wide',wide),('signed',original),('centered',z)]:
                    w,status,iv,near=result[:4]
                    need(list(w)==truth['words'] and near and status in (want,'HOLD'),'prior verdict')
                    need(result[6]==F,'margin')
                    codes[label]=[status,iv,result[8],sha(js(result))]
                    c=counts.setdefault(label+'_'+bucket,Counter())
                    c[status]+=1;c[iv]+=1;c['rule_'+result[8]]+=1
                    if label!='centered' and status!=want:moves[label+'_HOLD_to_'+want]+=1
                if t==4177:hist['first_omission_'+want]+=1
                hist[want]+=1;hist[('pos' if sign==1 else 'neg')+'_T']+=1
                digest.add(dict(T=u,group=bucket,status=want,centered_order=order(a)[1],gap_exponent=e,
                    raw=sha(js(raw)),bank=sha(js(b)),oracle=sha(js(truth)),margin=sha(js(F)),policies=codes,
                    nearest=''.join('%04x'%w for w in truth['words']),oracle_bits=truth['bits']))
        need(widths[0]==widths[1],'paired token metadata')
        need(max(map(abs,perturb))<<160 < max(map(abs,right)),'coefficient separation')
        cases.append(record)
    return dict(status='PASS',records=digest.close(),histogram=hist,groups=counts,changes=moves,
                main=sha(js(W)),secondary=sha(js(Q3)),tokens_per_request=47264,table=cases,
                interpretation='Matched YES and NO banks share all weight metadata, the exact nearest vector, and the query. Each gap lies strictly between 2^(-e-1) and 2^(-e).')
if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__);config(p)
    print(json.dumps(checks(p.parse_args()),sort_keys=True,indent=2))
