"""Exhaustive midpoint neighborhoods plus exact threshold and ambiguity controls."""
from pathlib import Path
from collections import Counter
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exercise import s,vote,midpoint

def grid():
    checks=Counter()
    mids=set(s.MID)
    assert len(mids)==0x3f80 and min(mids)==1 and max(mids)==511<<125
    for f in (102,498):
        v=1<<f
        for k,t in enumerate(s.MID):
            if f==498 and t>33:break
            for a in [-1,1]:
                b=(t*v)//2
                for j in range(-2,3):
                    x=a*(b+j)
                    assert s.contact(x,f)==midpoint(x,f)==(t if abs(j)<=1 else None)
                    target=k+int(j>0 or (j==0 and (k&1)))
                    if a<0 and target:target+=32768
                    assert vote.closest(x,v)[0]==target
                    checks['neighborhood_F'+str(f)]+=1
        for k in [-2,-1,0,1,2]:
            assert midpoint(k,f) is s.contact(k,f) is None and vote.closest(k,v)[0]==0
            checks['near_zero']+=1
    # Aligned doubled candidates, even non-midpoints and both neighboring residues.
    for j in range(126):
        for k in range(256 if j else 0,513):
            for shift in (-1,0,1):
                t=(k<<j)+shift
                if t<0:continue
                x=t<<101
                assert s.contact(x,102)==midpoint(x,102)==(t if t in mids else None)
                checks['aligned_tests']+=1
    return checks

def boundary():
    counts=Counter()
    for t in (1,257,259,511,514,257<<124,511<<125):
        for sign in (-1,1):
            for direction in (-1,0,1):
                for delta in (-1,0,1):
                    for e,d in [(109,1<<264),(512,1<<669)]:
                        y=t*d+direction*(d>>e)
                        n=sign*(y>>127)
                        assert abs(n)<<127==y
                        g=y-t*(d+delta)
                        expect=(1 if g>0 else -1) if abs(g)>((d+delta)>>e) else 0
                        assert s.compare(n,d+delta,t,e)==expect
                        counts['compare_'+str(e)]+=1
                        if e==512:
                            low=1<<264
                            x=sign*(t<<101)
                            fixed=lambda:(d+delta,[n]*4)
                            z,path=s.resolve(x,t,sign*((t*low)>>127),low,[(1,0,0,0,0)],0,fixed)
                            assert z==x+sign*expect
                            assert path==('q656' if expect else 'unknown')
                            counts[path]+=1
                        if e==109:
                            x=(n<<228)//(d+delta)
                            assert s.contact(x,102)==t
                            def uncertain():
                                assert not expect
                                return (1<<669,[sign*t<<542]*4)
                            z,path=s.resolve(x,t,n,d+delta,[(1,0,0,0,0)],0,uncertain)
                            assert z==(sign*((t<<101)+expect) if expect else x)
                            assert path==('q250' if expect else 'unknown')
                            counts['low_'+path]+=1
    for m in (257,259):
        t=m<<124
        for sign in (-1,1):
            x=sign*(t<<101)
            d=1<<264
            n=sign*t<<137
            def fail():raise ArithmeticError('proportionality was sufficient')
            rows=[(8,sign*m,0,0,0),(16,sign*2*m,0,0,0)]
            assert s.resolve(x,t,n,d,rows,0,fail)==(x,'tie')
            high=lambda:(1<<669,[sign*t<<542]*4)
            assert s.resolve(x,t,n,d,rows+[(8,-sign*m,0,0,0)],0,high)==(x,'unknown')
            counts['proportion_and_wrong_sign']+=1
    return counts

if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    print(json.dumps(dict(status='PASS',grid=grid(),intervals=boundary()),sort_keys=True,indent=2))
