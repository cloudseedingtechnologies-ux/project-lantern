
"""Post-study stress. Reproduce the frozen shortfall and test corrected dispatch in memory only."""
from pathlib import Path
from types import FunctionType
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as a
Q=(15,1)
def tied(p,split=True):
    # Cover the exp table while keeping just one projected score in high block 0.
    # At equal projected score every lane has -64.75 ticks.
    scores=[-2048+4096*i//(p-1) for i in range(p)]
    done=False
    for i,s in enumerate(scores):
        if 0<=s<64:
            if not done:done=True;continue
            scores[i]=next(j for j in range(64+s,2047,64) if j not in scores)
    rows=[]
    for i in range(512):
        x,y=a.key(scores[i%p])
        for j in range(4):
            v=-65+(j==0)
            move=int(split and i==50 and j==0)
            rows.append((x+move,y-15*move,v,v,v,v))
    return rows
def contact(p):
    # Step sequence from orbit_checks, embedded for self-contained replay.
    us=(1,1,2,3,3,5,4,7,1,2,5,1,3,4,7,11,1,13,2,1,5,3,1,2,5,1,4,3,7,6,9,8,2)
    z=[1]
    for u in us:z=[x-y for x,y in zip(z+[0]*u,[0]*u+z)]
    def count(v):
        c=1
        while (257*c+v)%4 or abs(257*c+v)>512*c:c+=1
        return c
    scores=[-2048+i for i in range(len(z))]+[-1914+3962*i//(p-len(z)-1)for i in range(p-len(z))]
    vals=z+[0]*(p-len(z));cs=[count(v)for v in vals]
    a.check(sum(cs)<=2048 and len(z)==134 and sum(z)==0,'construction')
    cs[0]+=2048-sum(cs)
    rows=[]
    for s,v,c in zip(scores,vals,cs):
        x,y=a.key(s)
        k,b=divmod(-(257*c+v)//4,c)
        for j in range(c):
            w=k+(j<b)
            rows.append((x,y,w,w,w,w))
    return rows

def decision(op,n,p,style):
    if style=='Light':return (105,),False
    base=op('Mult',7,n)
    def fits(slope,constant):
        return op('LtE',op('Add',base,op('Mult',slope,p)),24576-constant)
    if style!='Mono':
        if fits(68,3000):return (105,532),fits(88,3000)
        if fits(49,2050):return (532,),False
        if fits(38,2200):return (105,348),fits(58,2200)
    if fits(19,1250):return (348,),False
    return (105,),False
# Reuse the frozen body with a different local reference for dispatch.
# The release function, globals and files remain intact.
alt=FunctionType(a.scatter.run.__code__,dict(vars(a.scatter),reserve=decision))
def envelope(n,p,plan,cross):
    per={105:19,348:24,532:54}
    overhead={(105,):1100,(348,):1250,(532,):2050,(105,348):2200,(105,532):3000}
    return 7*n-5*p+sum(per[f]*p for f in plan)+20*p*bool(cross)+overhead[plan]
def scan():
    maxima={}
    reach={}
    for n in range(1,1025):
        for p in range(1,n+1):
            if 7*n+68*p<=21576:plan=(105,532);cross=7*n+88*p<=21576
            elif 7*n+49*p<=22526:plan=(532,);cross=False
            elif 7*n+38*p<=22376:plan=(105,348);cross=7*n+58*p<=22376
            elif 7*n+19*p<=23326:plan=(348,);cross=False
            else:plan=(105,);cross=False
            k='/'.join(map(str,plan))+(' cross'if cross else '')
            m=envelope(n,p,plan,cross)
            a.check(m<=24576,'corrected envelope')
            maxima[k]=max(maxima.get(k,0),m)
            reach[k]=max(reach.get(k,0),p)
    return dict(pairs=524800,maxima=maxima,max_scores=reach)
def run(s,mode,engine,cap):
    m=a.spectrum.Meter(cap)
    rom=a.spectrum.Reader(a.spectrum.public(),m)
    tr=dict(stages=[],attempts=0,classes=[],bins=0,zero_prefix=False,plan=(),proved_contact=False)
    try:y,w=engine(m.op,s.packet,*Q,rom,mode,tr)
    except a.spectrum.Stop:y,w='HOLD',();tr['stages']=[]
    return dict(decision=y,words=w,credits=m.credits,units=m.units,loads=rom.count,public_reads=rom.size,
                mult=m.mul_width,width=m.width,denied=m.denied,**tr)
def test(name,rows,mode):
    raw=a.wire(rows)
    s=a.compact.make(raw)
    a.compactness(rows,s)
    bins=a.groups(rows,Q)
    k,b,d=a.physical(bins)
    a.check(a.decision(k,b,d)=='YES','physical')
    unbounded=run(s,mode,a.scatter.run,100000)
    a.account(s,bins,Q,mode,unbounded)
    a.trace(bins,unbounded,b,d)
    reserve=a.reach.ceiling(s,unbounded)
    need=unbounded['credits']
    try:
        z=a.reach.ask(s,*Q,mode)
        result=z['decision']
        if z['denied']:
            a.check(z['decision']=='HOLD' and not z['words']and not z['stages'],'partial')
            result='denied'
    except ValueError as error:
        detail=error.args[0]
        a.check(detail==('reserve',s.n,len(bins),unbounded['plan'],need,reserve),'wrong exception')
        result='assertion'
    a.check(result==('denied'if need>24576 else 'assertion'if need>reserve else 'YES'),'failed to reproduce')
    corrected=run(s,mode,alt,24576)
    a.trace(bins,corrected,b,d)
    ceiling=envelope(s.n,len(bins),corrected['plan'],corrected['can_prove'])
    fee=corrected['credits']
    a.check(ceiling<=24576 and fee<=ceiling and corrected['decision']=='YES'
            and corrected['words']==k and not corrected['denied'],'corrected gate')
    a.check(run(s,mode,alt,fee)==corrected,'exact spend')
    for cap in [0,fee-1]:
        cut=run(s,mode,alt,cap)
        a.check(cut['denied']and not cut['words']and not cut['stages'],'shortened cap')
    return dict(id=name,raw=s.raw,mode=mode,sites=s.n,scores=len(bins),nearest=a.brief(k),
       original=dict(plan=unbounded['plan'],bound=reserve,diagnostic_required=need,status=result),
       diagnostic=dict(plan=corrected['plan'],bound=ceiling,actual=fee,mask=corrected['stages'][-1][-1],
                       words=a.brief(corrected['words']),short_caps=2))
def main():
    trials=[('tie'+str(p),tied(p),'Lift')for p in (226,227,228,239,287,288,307,308,408,512)]
    trials+=[('plain408',tied(408,False),'Plain')]
    trials+=[('residual'+str(p),contact(p),'Lift')for p in (408,497,498,525,559)]
    results=[test(*q) for q in trials]
    print(json.dumps(dict(scope='In-memory alternative dispatcher. No frozen source edits.',
          correction=scan(),rows=results),sort_keys=True,indent=2))
if __name__=='__main__':main()
