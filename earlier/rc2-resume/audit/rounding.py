"""Two exact, synthetic single-vs-double-rounding controls near +1.
No candidate data. The spacing one binade below 1 is 2**(-p).
"""
from fractions import Fraction as Q
from pathlib import Path
import json,struct,hashlib
def need(t,n):
    if not t:raise ValueError(n)
def rat(x):return f'{x.numerator}/{x.denominator}'
def rne(x,p):
    need(Q(1,2)<=x<=1,'control neighborhood')
    ix,rem=divmod(x*(1<<p),1)
    n=ix+int(2*rem>1 or (2*rem==1 and ix%2==1))
    return Q(n,1<<p)
def word(x,p):
    if p==53:raw=struct.pack('<d',float(x));y=struct.unpack('<d',raw)[0]
    elif p==24:raw=struct.pack('<f',float(x));y=struct.unpack('<f',raw)[0]
    elif p==8:raw=struct.pack('<f',float(x))[2:];y=struct.unpack('<f',bytes(2)+raw)[0]
    else:raise ValueError('precision')
    need(Q(y)==x,'nonrepresentable word')
    return raw
def vector(x,p):return (word(x,p)+bytes(63*{8:2,24:4,53:8}[p])).hex()
def main():
    tests=json.loads(Path('fresh-rc2/replay/results/tests.json').read_bytes())['numericEdges']
    result=[]
    for mode,p in [('FP32',24),('BF16',8)]:
        x=Q(1);lo=x-Q(1,1<<p);mid=(lo+x)/2
        d=Q(1,1<<70)
        k=mid-d
        half=rne(k,53);single=rne(k,p);double=rne(half,p)
        need(k-lo < x-k and 2*d<Q(1,1<<53),'strict distances')
        need(half==mid==Q(float(k)) and half!=k and double==x and single==lo,'rounding proof')
        need(int.from_bytes(word(lo,p),'little')%2==1 and int.from_bytes(word(x,p),'little')%2==0,'tie parity')
        need(rne(mid+d,p)==x and rne(rne(mid+d,53),p)==x,'other side positive control')
        need(10*abs(x-single)<=x and 10*abs(x-double)<=x,'tolerance')
        expected=['binary64 intermediate hits midpoint ','double rounding loses evidence but keeps accuracy ','direct single rounding ','non-binary64 factor rejected ']
        need(all(t+mode in tests['tests'] for t in expected),'original test cases')
        case=dict(index=28,mode=mode,precision_bits=p,nominal=vector(x,53),shrink_exact=rat(k),midpoint=rat(mid),below_midpoint=rat(d),
            lower_distance=rat(k-lo),upper_distance=rat(x-k),rounded_binary64=vector(half,53),
            direct=dict(final=vector(single,p),first_word='0x'+word(single,p)[::-1].hex(),first_value=rat(single),minimum_output_charge=rat(x-single),accuracy='PASS',rounding='PASS'),
            via_binary64=dict(final=vector(double,p),first_word='0x'+word(double,p)[::-1].hex(),first_value=rat(double),minimum_output_charge='0/1',accuracy='PASS',rounding='FAIL under exact shrink'),
            stale_output_charge_after_direct='FAIL for zero charge',factor_is_binary64=False,full_words=64,
            reasoning='The exact product is closer to the lower word. Its distance to the binary64 midpoint value is below half of one binary64 step. At the target tie the upper word is even. A stated exact multiplication must round directly.')
        result.append(case)
    return dict(scope='Synthetic controls in the unchanged frozen suite and a separate exact rational implementation. No measured Build 4 or Carbon outcome.',tolerance='1/10',order='little-endian words in coordinate order',controls=result)
if __name__=='__main__':print(json.dumps(main(),indent=2))
