"""Which dyadic precision suffices for exact positive normalization with tied weights
and the nearest binary64 nominal on every test? Prove minimality by a missed cell.
"""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from propose import *

def nominal_cell(target):
    lo,hi=target;y=nearest(lo)
    check(y==nearest(hi) and lo>=0,'uniquely rounded magnitude')
    if y==0:return F(0),p2(-1075)
    u=p2(max(log(y),-1022)-52);e=int(y/u)
    vl=y-(u/2 if e==(1<<52) and y>p2(-1022) else u);vr=y+u
    check(nearest(vl)==vl and nearest(vr)==vr,'neighbors')
    return (y+vl)/2,(y+vr)/2
def tight(profiles,refs):
    # Relax all tie policies by retaining both endpoints. Proving the larger
    # set empty proves the smaller set empty as well. Verify each witness by RN.
    record={}
    for name,r in profiles.items():
        if r['m']!=131:continue
        p=dict(r);bounders={}
        lo=p['lot'];hi=p['hit']
        for i,ref in enumerate(refs):
            k,m,a,amp,_,_=layout(ref)
            if name!=k or not amp:continue
            t=sorted(abs(F(v)) for v in ref['target'][:2])
            x,y=nominal_cell(t);x/=abs(amp);y/=abs(amp)
            if x>lo:bounders['lower_index']=i;lo=x
            if y<hi:bounders['upper_index']=i;hi=y
        check(lo<=r['tr'][0]<=r['tr'][1]<=hi,'reference and nominal cell')
        p['lot']=lo;p['hit']=hi
        k=1074
        while choose(p,k)[0] is None:
            k+=1;check(k<1153,'unbounded')
        c,good=choose(p,k);d,bad=choose(p,k-1)
        check(d is None,'minimal')
        w=F(c[1],1<<k)
        for ref in refs:
            if layout(ref)[0]==name:
                check(nearest(w*layout(ref)[3])==nearest(F(ref['target'][0]))==nearest(F(ref['target'][1])),'attainment')
        record[name]=dict(minimum=k,closed_cell=[str(lo),str(hi)],binding=bounders,preceding=bad,attained=good,
                         winner_integer=str(c[0]),tail_integer=str(c[1]))
    return record

def test(old,model,out):
    refs,frames,p,s,fam=known(old,model)
    profiles=profile(refs,frames,p,s);lim=tight(profiles,refs)
    k=max(s['minimum'] for s in lim.values())
    check(k==1093,'precision')
    patterns={t:shape(r,k,True) for t,r in profiles.items()}
    pack=[];counts=Counter();tables=defaultdict(Counter);comp=[];layouts=Counter()
    for i,(ref,frame) in enumerate(zip(refs,frames)):
        name,m,*_=layout(ref)
        z=certified(ref,patterns[name],k);h=rational(bytes.fromhex(z['h'])[::-1].hex())
        l,u=endpoints(ref['target'])
        check(h==nearest(l)==nearest(u),'nominal RN')
        pack.append(dict(index=i,**z));counts['nominal_RN']+=1
        if z['pre']=='0000000000000000':counts['zero_pre']+=1
        if patterns[name]['scaled_compatible']:counts['also_in_scaled_boxes']+=1
        for fmt,digits in [('FP64',53),('FP32',24),('BF16',8)]:
            d=z['modes'][fmt];ok=d['deliver']
            final=rn(h,digits)
            check(final==rn(l,digits)==rn(u,digits),'unambiguous final rounding')
            for sw in (1,0):
                stat=fmt+('_ON' if sw else '_OFF')
                if not ok:counts['no_delivery']+=1
                else:counts['nearest_deliveries']+=1
                if ok:check(final!=0 or l==u==0,'zero criterion')
                if not ok:
                    a,b=sorted([abs(l),abs(u)])
                    check(l*u>0 and 10*rn(9*a/10,digits,True)>11*b,'no feasible format')
                for lab in ['sequential','grouped']:
                    b=frame[lab]['modes'][fmt];check(b['would_pass']==ok,'decision changed')
                    if ok:
                        oldval=rational(b['counterfactual_z_hex'])
                        if oldval!=final:
                            check(max(abs(final-l),abs(final-u))<max(oldval-u,l-oldval),'strictly better')
                            kind='closer'
                        else:kind='equal'
                    else:kind='both_withhold'
                    tables[lab][stat+'_'+kind]+=1
                    tables[lab][kind]+=1
    for g in fam:
        check(len({(pack[j]['axis'],pack[j]['h'],pack[j]['pre'],line(pack[j]['modes'])) for j in g['indices']})==1,'variant order')
    check(counts['nearest_deliveries']==2748 and counts['no_delivery']==960 and len(fam)==190,'ledger')
    out.mkdir(mode=0o700)
    report(out/'profiles-1093.json',dict(bits=k,encoding='uq2304.'+str(k),groups=patterns))
    write(out/'proposal-1093.jsonl',b''.join(map(line,pack)))
    report(out/'precision.json',dict(global_fraction_bits=k,conditional_minimum_by_tail_gap=lim,counts=counts,
        exact_positive_frames=len(pack),permutation_families=len(fam),comparisons=dict(tables),
        scope='New analytical construction. Fixed grid, tied winners, same gap class uses one coefficient, exact mass, positive public-box centers, rounded nearest nominal. No native or historical claim.'))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=4:raise SystemExit('usage: python3 -IBS precision.py OLD MODEL_DIR NEW_OUT')
    test(*map(Path,sys.argv[1:]))
