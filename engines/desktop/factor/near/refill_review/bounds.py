"""Exact constants, implications and one abstract word-change control."""
import sys,json,math
from fractions import Fraction as Q
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from refill_ref import vote
from forward import hold


def bound():
    def variance(scale,ticks):
        return Q((1<<132)*ticks,(1<<scale)-ticks)
    u=Q(1,1<<498)
    err=variance(656,511)/u
    hold(err<1/Q(1<<17),'Q656 covariance')
    hold(variance(250,64)<Q(1,1<<111),'Q250 marking')
    hold(variance(560,511)*(1<<408)<Q(1,2048),'Q560 error')
    # Cost f_z(t)=100(t-z)^2-t^2, f'_z(t)=200(t-z)-2t.
    # Lower bound on changed old cost slope at the fine center.
    old=100-34
    new=200*(Q(1,2)+2*u)+34
    for f in range(336,409,8):
        h=Q(1,1<<f)
        # The old box contains the fresh center with h/2 to spare on either side.
        slack=2*h-(h+variance(560,511)+(1+err)*u)
        hold(slack>h/2 and 2*u<h/2,'nesting')
        hold(new*2*u<old*h/2,'changed cost')
    # Uniform worst case for at most four active lanes.
    D=2*(3+err)*u
    hold(9*(Q(1,4)-variance(250,64))>11*D,'zero excluded')
    band=Q(11,10)*D/(Q(10,11)-D)
    hold(band<Q(7261,1000)*u<1/Q(1<<495),'HOLD band')
    sizes=[]
    for count in range(2049):
        extra=2*int(count>=255)+(((8+count.bit_length()+1)//2)if count else 0)
        hold(12*extra<=68+count,'capacity')
        if 12*extra==68+count:sizes.append(count)
    hold(sizes==[4,16] and 257*68+2048==1627*12,'sharp capacity')
    return dict(status='PASS',wire_max=1884,tight_counts=sizes,precision_pairs=10,
                scaled_Q656_error_below='2^-17',relative_HOLD_band_below='2^-495')


def flip():
    # Abstract boxes, deliberately separate from any physical stream evidence.
    a=(1<<419)+1
    b=((1000<<380)-math.isqrt(199<<760))//198+2
    hold((1000*(1<<380)-198*(b-2))**2>199<<760 and
         (1000*(1<<380)-198*(b-1))**2<199<<760,'root floor')
    truth=(Q(a,1<<420),Q(b,1<<380),Q(0),Q(0))
    obs=[]
    for f in (226,306,330,408,498):
        c=tuple(x*(1<<f)//1 for x in truth)
        w,v=vote(c,f,2,12)
        hold(v==('HOLD' if f<=330 else 'YES'),'prior result')
        hold(w==(int(f==498),5,0,0),'word')
        if v=='YES':
            hold(sum(t*t-100*(t-z)**2 for t,z in zip(truth,w,strict=True))>0,'delivery')
        obs.append([f,w,v])
    return obs


if __name__=='__main__':print(json.dumps(dict(bounds=bound(),abstract=flip()),sort_keys=True))
