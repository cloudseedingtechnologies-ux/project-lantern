"""Deterministic controls for referee.py. No recorded outcomes are read."""
import json,sys,hashlib
from fractions import Fraction
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from referee import A, MAX_INDEX, POS, need, raw, make_bank, solve, nearest_index, weight_box

def exercise():
    counts = dict(positive=0,negative=0,grid_checks=0,power_checks=0)
    def test(ok):
        need(ok,"positive control "+str(counts["positive"]))
        counts["positive"] += 1
    def reject(f):
        try:
            f()
        except ValueError:
            counts['negative']+=1
            return
        raise AssertionError("accepted invalid record")
    def word(x):return [x]+[0]*63
    def rec(i, j=0, n=1, a=-144):return [a,j,word(raw(i)),n]
    # Neighboring BF16 values at every scale, both signs. Include ties and
    # rationals 1/4 and 3/4 across each interval, without decimal arithmetic.
    for i in range(MAX_INDEX):
        a,b=POS[i:i+2]
        for k,want in ((1,i),(2,i+i%2),(3,i+1)):
            for s in (-1,1):
                need(nearest_index(s*((4-k)*a+k*b),4)==s*want,'nearest grid')
                counts['grid_checks']+=1
    # Independent exact rational Taylor reference for the exp recurrence.
    for tick in (0,1,-1,A,-A,A//3,-(A//3),A-1):
        x = Fraction(abs(tick),A);total=term=Fraction(1)
        for i in range(1,97):
            term*=x/i
            total+=term
        l,h=total,total+2*term*x/97
        if tick<0:l,h=1/h,1/l
        for j,(a,b) in enumerate(weight_box(tick,256)):
            need(a<=(1<<256)*l**j<=(1<<256)*h**j<=b,'power bound')
            counts['power_checks']+=1
    for t in (0,1,-1,A,-A):
        b = make_bank([rec(1,0),rec(-1,0)])
        r=solve(b,t,word(1))
        test(r['zero'] and r['equality'] and r['feasible'] and not any(r['words']) and not r['delivered_pass'])
        for i in (1,-1,2,-2,127,-127,128,-128,MAX_INDEX,-MAX_INDEX):
            r=solve(make_bank([rec(i,6,65536,0)]),t,word(raw(i)))
            test(r['words']==word(raw(i)) and r['feasible'] and not r['equality'] and r['delivered_pass'])
        for n_zero,feas,equality in ((0,True,False),(1,True,True),(2,False,False)):
            b=make_bank([rec(1,6,10)]+([rec(0,6,n_zero)] if n_zero else []))
            r=solve(b,t,word(0))
            test(r['words']==word(1) and r['feasible']==feas and r['equality']==equality and not r['delivered_pass'])
        r=solve(make_bank([rec(1,0,8),rec(2,0,1)]),t,word(1))
        test(r['feasible'] and r['equality'] and r['delivered_equality'])
        for i in (0,1,127,128,255,256,MAX_INDEX-1):
            for s in (-1,1):
                b=make_bank([rec(s*i,1),rec(s*(i+1),1)])
                r=solve(b,t)
                test(r['words']==word(raw(s*(i+i%2))) and len(r['proof']['ties'])==1)
    for sign in (-1,1):
        b=make_bank([rec(0,0),rec(sign,1)])
        test(solve(b,1)['words']==word(raw(sign)) and not solve(b,1)['feasible'])
        test(solve(b,-1)['words']==word(0) and not solve(b,-1)['feasible'])
    z = make_bank([rec(0)])
    for bad in (True,-A-1,A+1,1.0,None):
        reject(lambda:solve(z,bad))
    for bad in ([],[rec(0,0,65537)],[rec(0,0,0)],[rec(0,0,True)],
                [rec(0,0,2,-145)],[rec(0,7)],[rec(MAX_INDEX+1)],[rec(0x7f80)]):
        reject(lambda:make_bank(bad))
    reject(lambda:solve(z[1:],0))
    reject(lambda:solve(z,1,[0]*63))
    reject(lambda:solve(z,1,[0x7fc0]*64))
    # Positive and negative receipt controls exercise a change in coordinate 64.
    expected=solve(z,1)
    changed=word(0);changed[-1]=1
    test(expected['words']!=changed and not solve(z,1,changed)['delivered_pass'])
    test(solve(z,1,expected['words'])['delivered_pass'])
    return counts
if __name__=='__main__':print(json.dumps(exercise(),sort_keys=True))
