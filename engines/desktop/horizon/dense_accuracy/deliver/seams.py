"""Independent finite check of every legal magnitude code and both sign orientations."""
from pathlib import Path
from collections import Counter
from fractions import Fraction
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import study
from study import check,taylor

def run():
    h=hashlib.sha256()
    counts=Counter()
    K=1<<104
    for s in range(127):
        d=K<<s
        for q in range(2048 if s else 0,4096):
            code=(s<<11)+q
            t=max(0,(code>>11)-1)
            check((t,code-(t<<11))==(s,q),'magnitude')
            k,r=divmod(q,16)
            v=128*s+k+(r>8 or (r==8 and k%2))
            for negative in (False,True):
                x=(-1 if negative else 1)*q*d
                result=v|32768*negative
                if q:
                    check(result==taylor.nearest(x,108),'rounding')
                counts['signed']+=1
                for radius,allow,key in ((d-1,q!=0 and r!=8,'narrow'),(2*d-1,q>=2 and abs(r-8)>=2,'wide')):
                    if not allow:continue
                    check(taylor.nearest(x-radius,108)==result==taylor.nearest(x+radius,108),'seam '+key)
                    counts[key]+=1
                h.update(result.to_bytes(2,'little'))
    m=(56*2048<<110)+1
    n=(56*262144<<110)+1
    gap=(n+128*m)<<130
    check(gap<2**265,'compact interval')
    c=Fraction(250,16)
    error=(Fraction(5,1024)+Fraction(5,4)/c)/(1-Fraction(1,1024)-Fraction(1,4)/c)
    check(error==Fraction(10865,125827) and 10*error<1,'relative')
    # At most 19 pages containing floor(128/w) groups of four high lanes.
    peak=0
    for n in range(1,545):
        w=min(64,128//((n+18)//19));f=min(522,8*w+12)
        pages=(n+128//w-1)//(128//w)
        check(pages<=19 and f+7<=8*w+19,'room')
        check(n<=57 or f<=268,'low exponent')
        for y in (-33<<f,-1,0,1,33<<f):
            high=y>>20
            check(-(1<<(w*8-2))<=high<(1<<(w*8-2)),'sign')
            for mask in (0,1):
                z=(high&((1<<(w*8))-1))^(mask<<(w*8-1))
                check((z>>(w*8-1))^(z>>(w*8-2)&1)==mask,'masked')
                b=z&((1<<(w*8-1))-1)
                if b>>(w*8-2):b-=1<<(w*8-1)
                check(b==high,'exact high')
        peak=max(peak,pages)
    return dict(cases=counts,limit=str(error),sha256=h.hexdigest(),tail_counts=544,peak_tail_pages=peak)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
