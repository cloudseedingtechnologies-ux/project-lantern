"""Linear-in-score-count alternative for exact 1/10 numerical votes.
Independent exponential bounds and component intervals. Shares only the
BF16/input and final-word interface with referee.py. May return HOLD.
"""
from pathlib import Path
from functools import lru_cache
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from referee import SCORE,VALUE_SHIFT,need,sha,decode,group,project,FORMATS

CUT=4096
def upward(a,d):return (a+d-1)//d
@lru_cache(None)
def log2(w):
    """Outward scaled ln 2 via 2 atanh(1/3), geometric tail ratio < 1/9."""
    t=3
    a=b=0
    for j in range(w.bit_length()):
        d=(2*j+1)*t
        if 2*w<d:return a,b+upward(18*w,8*d)
        a+=2*w//d;b+=upward(2*w,d);t*=9
    raise ArithmeticError('ln 2 budget')
@lru_cache(65536)
def exponential(g,p):
    """exp(-g/2^266) is in [a,b] times 2^(-p-r). No FP arithmetic."""
    need(g>=0,'non-negative gap')
    d=1<<p
    if not g:return d,d,0
    if g>=CUT*SCORE:return 0,d,CUT
    w=d<<32
    l,h=log2(w)
    r=(g*w)//(SCORE*h)
    if r>=CUT:return 0,d,CUT
    x=g*w//SCORE-r*h
    y=upward(g*w,SCORE)-r*l
    need(0<=x<=y<=w,'residual in [0,1]')
    # Enclose exp(u) for x/w <= u <= y/w by a positive Taylor series.
    termlo=termhi=lo=hi=w
    for j in range(1,p+48):
        termlo=(termlo*x)//(w*j)
        termhi=upward(termhi*y,w*j)
        if termhi<=1:
            # At and after j, remaining ratios are <=1/(j+1) <=1/2.
            hi+=2*termhi
            break
        lo+=termlo;hi+=termhi
    else:raise ArithmeticError('series budget')
    a=(d*w)//hi;b=upward(d*w,lo)
    need(0<a<=b<=d,'positive reciprocal')
    return a,b,r
def lengths(interval):
    lo=hi=0
    for a,b in interval:
        need(a<=b,'reversed interval')
        lo+=max(0,a,-b)**2
        hi+=max(abs(a),abs(b))**2
    return lo,hi
def evaluate(g,z,p):
    # If z is exactly zero, score groups with zero total value contribute to
    # neither side. Eliminate them before the common shift.
    if not any(z):
        g=tuple(t for t in g if any(t[2]))
        if not g:return 'PASS',dict(reason='exact group cancellation')
    peak=max(t[0] for t in g)
    factors=[exponential(peak-s,p) for s,n,t in g]
    common=max(r for a,b,r in factors)
    Y=[[0,0] for _ in range(64)]
    H=[[0,0] for _ in range(64)]
    for (s,n,vec),(a,b,r) in zip(g,factors,strict=True):
        a<<=common-r;b<<=common-r
        for c,v in enumerate(vec):
            v<<=VALUE_SHIFT
            if v:
                if v>0:Y[c][0]+=a*v;Y[c][1]+=b*v
                else:Y[c][0]+=b*v;Y[c][1]+=a*v
            x=n*z[c]-v
            if x:
                if x>0:H[c][0]+=a*x;H[c][1]+=b*x
                else:H[c][0]+=b*x;H[c][1]+=a*x
    ylo,yhi=lengths(Y);elo,ehi=lengths(H)
    verdict='PASS' if 100*ehi<=ylo else 'FAIL' if 100*elo>yhi else 'HOLD'
    return verdict,dict(error_squared=(elo,ehi),target_squared=(ylo,yhi),factor_exponent=-2*(1074+p+common),
                        pivot_score_units=peak)
def vote(g,out,mode,schedule=(64,128,320,768)):
    need(mode in FORMATS and g and schedule,'mode, scores, or schedule')
    if out is None:return dict(status='REFUSAL')
    z=decode(out,mode)
    for p in schedule:
        s,r=evaluate(g,z,p)
        if s!='HOLD':break
    return dict(status=s,bits=p,interval_sha256=sha(repr(r).encode('ascii')))
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('rkv1',type=Path)
    ap.add_argument('head',type=int)
    ap.add_argument('mode',choices=FORMATS)
    ap.add_argument('z64le',type=Path)
    a=ap.parse_args()
    raw=a.rkv1.read_bytes();src=project(raw,a.head);out=a.z64le.read_bytes()
    print(json.dumps(dict(rkv1_sha256=sha(raw),stored_sha256=sha(src),head=a.head,mode=a.mode,
          z_sha256=sha(out),accuracy=vote(group(src),out,a.mode),runtime_proof='HOLD'),sort_keys=True))
