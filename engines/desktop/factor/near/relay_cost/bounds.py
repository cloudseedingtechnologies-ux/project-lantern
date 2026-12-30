"""Check algebraic resource envelopes, independent of the challenge data."""
from pathlib import Path
import sys,json
from fractions import Fraction as Q
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cost


def must(test,msg):
    if not test:raise ArithmeticError(msg)


def bounds():
    # The same 257 positions are visited even when a projected key is empty.
    init=[cost._cost(cost._walk(p)[0])for p in range(1,17)]
    must(set(init)=={9473},'steps')
    ratio=4+16+1+4+1+1+2+2*13
    marked=max(init)+257+30*257+4*5+4*ratio
    prefix=dict(range=20480,group=10240,mask=1041,steps=1309,validation=96,
                grid=32768,keys=128*10+256+5,survey=32*128*16+160,tests=12*32)
    setup=sum(prefix.values())+32*max(36,marked)
    must(setup==699315,'seal upper')
    mem=cost.memory(128,True)
    must(sum(mem.values())==65022,'scratch')
    # Geometric guard for the ordinary route. Its worst ratio decreases with L.
    r=Q(4,1<<102)
    worst=(1+Q(15,256)+r)/(15-r)
    must(worst<Q(1,10),'ordinary')
    # Smallest legal Q250 mean lies within 2^-111 unit of the truth.
    err250=Q(64<<132,(1<<250)-64)
    err656=Q(511<<132,(1<<656)-511)
    must(err250<Q(1,1<<111) and err656<Q(1,1<<515),'errors')
    must(16+err250+err656+Q(1,1<<498)<17,'center')
    # Query cost A=sum[(10*(x-grid))^2-x^2]. Only use width-legal products.
    u=1<<498
    must(4*(100*(2*u+4)+68*u+4)<1073*u,'strict cushion')
    must((22*u).bit_length()<=503,'short multiply')
    must((4*((22*u)*(22*u))).bit_length()<=1007,'short sum')
    must((171*u).bit_length()<=506,'long multiply')
    must((4*((171*u)*(171*u))).bit_length()<=1014,'long sum')
    # At most 18 active short-ordinary credits, 22 active short-marked credits.
    first=max(21+4*18,18+4*22)
    full=first+(13+4*44)+(5+4*22)
    must(full==388 and full<=24576,'query upper')
    return dict(status='PASS',setup_upper=setup,phase_max=prefix,
                marked_upper=marked,ratio_upper=ratio,walk=init[0],
                query_short_upper=first,query_with_fallback_upper=full,
                input_range_checks_included=20480,query_argument_range_outside_tariff=3,
                scratch_upper=sum(mem.values()),spare=65536-sum(mem.values()),
                max_setup_multiplier=351,max_setup_result=991,
                max_query_multiplier=506,max_query_result=1014)


if __name__=='__main__':print(json.dumps(bounds(),sort_keys=True,indent=2))
