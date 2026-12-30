"""Check missing-row counts and scales of the expected-cost construction.
This audit checks block accounting. It does not measure latency.
"""
import json

def test(c,msg):
    if not c: raise ArithmeticError(msg)
def sequence(q,max_t):
    for t in range(1,max_t+1):
        for _ in range(t**(q-1)):
            yield t

def audit(q,d,limit):
    n=prev=0
    live={}
    prev_block=None
    checks=levels=0
    for t in sequence(q,limit):
        # At start, live excludes the previous block and current block.
        seen=0;C=1
        while C<=t:
            seen+=C;C*=1<<d
        test(seen<=2*t,'build work')
        # Missing cardinality bound is monotone between commits.
        # Check both ends, deferring the previous commit to after the last query.
        for total in (n+1,n+t):
            C=1;lev=0
            while C**(q+1)<=t:
                have=live.get(C,0)
                omitted=total-have
                test(omitted<=3*t,'missing work')
                pending=total-n+prev
                test(have==max(0,n-prev-before_at(q,C)),'prefix suffix union')
                test(omitted<=pending+C**(q+1),'omitted charge')
                checks+=1;lev+=1;C*=1<<d
            levels=max(levels,lev)
        if prev_block:
            C=1
            while C<=prev:
                live[C]=live.get(C,0)+prev
                C*=1<<d
        n+=t
        prev=prev_block=t
    return dict(q=q,d=d,last_n=n,checked_counts=checks,max_levels=levels)

def before_at(q,C):
    return sum(t**q for t in range(1,C))

if __name__=='__main__':
    print(json.dumps([audit(q,d,t) for q,t in [(1,1024),(2,128),(3,32)]
                      for d in (1,2,3)],sort_keys=True,indent=2))
