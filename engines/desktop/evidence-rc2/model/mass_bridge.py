"""Track exact center mass independently of box feasibility for both projections.
General mass is represented as a sparse sum of exact dyadics, keeping exponents
such as -94548 separate until comparisons. This is model output only.
"""
from collections import Counter,defaultdict
from fractions import Fraction as F
from functools import lru_cache
from admission import need,sha,line,put,report,word,rn,power
from dyadic import y_up,prev,nxt,frombits,join,Z,O,U,covered
from enclose import verify_weight
def split(x):
    h=rn(x);r=x-h
    need(rn(r)==r,'TwoSum residual')
    return h,r
@lru_cache(None)
def reduction(dot,ref):
    # Check the effect of the common shift on the rounded argument endpoints.
    g=sum(ref)-sum(dot)
    d1,e1=split(dot[0]-ref[0]);d2,e2=split(dot[1]-ref[1])
    s1,r1=split(d1+d2);s2,r2=split(e1+e2);dm,r3=split(s1+s2)
    err=y_up(y_up(abs(r1)+abs(r2))+abs(r3))
    need(abs(dm+g)<=err and -dm==rn(g),'common shift')
    if g==0:
        need(dm==err==0,'winner')
        return ('0','0')
    need(dm<0 and -dm>err,'positive magnitude')
    top=nxt(rn(-dm+err)) if err else -dm
    bot=prev(rn(-dm-err)) if err else -dm
    need(bot<=g<=top and bot>0,'sign reversal bracket')
    hi=nxt(top);lo=prev(bot)
    h=nxt(rn(g));l=prev(rn(g))
    if rn(g)!=g:h=nxt(h);l=prev(l)
    need((lo,hi)==(l,h),'short formula')
    return word(lo),word(hi)
def terms(counter):
    return [[str(c),k] for k,c in sorted(counter.items(),reverse=True) if c]
def sign(x):return 'equal' if x==1 else 'below' if x<1 else 'above'
def value(counter):return sum((power(k)*c for k,c in counter.items()),Z)
@lru_cache(None)
def read_box(g,m,L,H):
    rec=verify_weight(g,m,L,H);e=rec['scale_pow2']
    l,c,u,r=[frombits(rec[k+'_hex']) for k in ('lower','mid','upper','radius')]
    need(0<=l<=c<=u and c-r<=l and c+r>=u,'scaled projection')
    pl=join(l,e,False);pu=min(O,join(u,e,True))
    pc=min(pu,max(pl,rn(rn(pl/2)+rn(pu/2))))
    pr=max(y_up(pc-pl),y_up(pu-pc))
    need(0<=pl<=pc<=pu<=1 and pc-pr<=pl and pc+pr>=pu,'public projection')
    need(pl<=l*power(e) and (pu>=u*power(e) or pu==1),'scaled to public')
    return (sha(line(rec)),e,(l,c,u,r),(pl,pc,pu,pr))

def mass(cases,model,out):
    public={};intervals={};counts=defaultdict(Counter);results=[];tools={}
    for i,frame in cases.items():
        g=frame['gaps'];m=g.count(0);dots=frame['dots'];mx=max(dots)
        # Validate the whole multiset of physical arguments, including common shifts.
        for (dot,gap),n in Counter(zip(dots,g)).items():
            a=reduction(dot,mx)
            need(intervals.setdefault(str(gap),a)==a,'translated gap identity')
        terms_by_frequency=Counter(zip(g,frame['values']))
        for label in ('sequential','grouped'):
            test=model[i][label];L,H=test['L'],test['H']
            boxes={F(g0):key for g0,_,key in test['weight_keys']}
            sc=[defaultdict(F) for _ in range(4)]
            pc=[Z,Z,Z,Z];mid=defaultdict(F);wch=defaultdict(F)
            for (gap,v),count in terms_by_frequency.items():
                key,e,b,p=read_box(gap,m,L,H)
                need(boxes[gap]==key,'bracket key')
                h={k:word(x) for k,x in zip(['lower','mid','upper','radius'],p)}
                need(public.setdefault(key,h)==h,'public consistency')
                for k in range(4):
                    sc[k][e]+=count*b[k];pc[k]+=count*p[k]
                mid[e]+=b[1]*count*v;wch[e]+=b[3]*count*abs(v)
                if not p[1] and p[3]:
                    counts[label]['public_zero_centers_positive_radius']+=count
                counts[label]['positions']+=count
            l,c,u,r=map(value,sc);pl,cp,pu,rp=pc
            need(l<=1<=u and c-r<=1<=c+r,'scaled box and radius mass')
            need(pl<=1<=pu and cp-rp<=1<=cp+rp,'public box and radius mass')
            v=value(mid);b=value(wch)
            need(b<=test['bw'] and abs(v-test['h'])<=test['bar'],'separate charges')
            need(covered(v,test['bw'],model[i]['lo'],model[i]['hi']),'weight vs reference')
            need(test['pre']>=test['bar']+test['bw'],'pre budget')
            for ch,total in [('scaled',c),('public',cp)]:
                counts[label][ch+'_'+sign(total)]+=1
                counts[label]['winners_'+str(m)+'_'+ch+'_'+sign(total)]+=1
            counts[label]['frame_count']+=1
            results.append(dict(index=i,variant=label,scaled_center=terms(sc[1]),scaled_status=sign(c),
                    public_center=str(cp),public_status=sign(cp),signed_weight_value=terms(mid),
                    required_weight_charge=terms(wch),boxes_contain_one=True,charge_inequalities=True))
    need(len(public)==39,'classes')
    for k,t in counts.items():
        need(t['positions']==81576 and t['frame_count']==618,'frame count')
    report(out/'mass-summary.json',dict(gap_input_hex=intervals,counts=dict(counts),projection_hex=public,
          scope='Model predictions. Public means the binary64 weight API, not PUBLIC_STORE acquisition. No candidate measurements.'))
    put(out/'masses.jsonl',b''.join(line(r) for r in results))
    return counts
