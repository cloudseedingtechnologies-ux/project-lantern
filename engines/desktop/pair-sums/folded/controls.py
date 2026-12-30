"""Format, conservation, signed-lane and refusal regressions."""
from pathlib import Path
import sys,hashlib,json,itertools,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fold33 import *


def tests(source):
    tab=Tables(d.coeffs(source))
    failures=[]
    def rejects(label,fn,*args):
        try:fn(*args)
        except ValueError:failures.append(label)
        else:raise AssertionError(label)
    def malformed(label,data):
        rejects(label,decode,bytes(data),hashlib.sha256(bytes(data)).digest())
    def row(v=1,m=1):
        return (8,-8,8),tuple([0]*60+[-4]),((v,)*64 if type(v) is int else v),m
    # Key rank and physical ordinals use every axis triple and a changing sparse key.
    rng=random.Random(718882)
    for i,a in enumerate(itertools.product(range(-8,9),repeat=3)):
        b=[0]*61
        for _ in range(i%5):b[rng.randrange(61)]+=rng.choice((-1,1))
        args=(a,tuple(b),1+i%1024,i%512)
        need(decode_key(key_id(*args))==args,'key roundtrip')
    need(decode_key(key_id((8,8,8),row()[1],1024,511))==((8,8,8),row()[1],1024,511),'max key')
    # Canonical order is v then -v+delta because all v coordinates are -15.
    for code in range(129):
        w=[15]*64
        if code:w[(code-1)%64]+=1 if code<=64 else -1
        rs=[row(-15,512),row(tuple(w),512)]
        ordinary=encode(rs)
        need(encode(rs,True,True)==ordinary and possible(rs),'bad prefilter')
        st=Query(*ordinary,tab)
        need(st.p==1 and ordinary[0][22]==code and decode(*ordinary,restore=True)==rs,'delta encoding')
        for ww in ([tab.bound,-tab.bound],[1,1],[-tab.bound,1]):
            need(16*sum(abs(x)*512 for x in ww)<st.limit,'bounded lanes')
            naive=[sum(weight*r[2][j]*r[3] for weight,r in zip(ww,rs)) for j in range(64)]
            need(st._weighted(ww)==naive,'correction or signed unpack')
    p=[row(-2),row(2),row(7),row(12)]
    need(Query(*encode(p),tab).p==1 and decode(*encode(p),restore=True)==p,'partial matching')
    alt=[row(-1),row(1,2)]
    need(not possible(alt) and Query(*encode(alt),tab).p==0,'unequal mass fallback')
    w=[15]*64;w[12]=w[13]=14
    alt=[row(-15),row(tuple(w))]
    need(possible(alt) and Query(*encode(alt),tab).p==0,'prefilter false positive')
    # Domain and packet failures, including malformed data with recomputed checksum.
    for label,rs in [('empty',[]),('out_of_range_value',[row(17)]),('boolean_mass',[row(0,True)]),
                     ('mass_cap',[row(m=1024),row()]),('zero_mass',[row(0,0)]),
                     ('row_cap',[row()]*513),('bad_dimension',[row()[:-2]+((0,)*63,1)]),
                     ('sparse_budget',[((8,0,0),tuple([1]*61),(0,)*64,1)])]:
        rejects(label,encode,rs)
    packet,pin=encode([row(-16),row(16)])
    rejects('stale_sha256',decode,packet,b'\0'*32)
    malformed('truncated',packet[:-1])
    malformed('trailing',packet+b'\0')
    malformed('reserved_rank',packet[:-41]+CODES.to_bytes(41,'little'))
    malformed('duplicate_ordinal',packet[:15]+packet[8:15]+packet[22:])
    malformed('delta_129',packet[:22]+bytes([129])+packet[23:])
    malformed('impossible_partner',packet[:22]+bytes([1])+packet[23:])
    malformed('opposite_tokens',packet[:8]+(6).to_bytes(7,'little')+packet[15:])
    malformed('bad_magic',b'XXXX'+packet[4:])
    increase=int.from_bytes(packet[15:22],'little')+4913*COUNT
    malformed('mismatched_masses',packet[:15]+increase.to_bytes(7,'little')+packet[22:])
    over=int.from_bytes(packet[15:22],'little')+4913*COUNT*1024
    malformed('ordinal_overflow',packet[:15]+over.to_bytes(7,'little')+packet[22:])
    q=[(('control','zero',1,0,1,0),(0,0,0),(0,)*61)]
    st=Query(*encode([row(0,1024)]),tab)
    zero=list(st.run(q))
    need(zero==list(d.Raw([row(0,1024)],d.coeffs(source)).run(q)) and zero[0]['original']=='HOLD'
         and zero[0]['hex'] is None,'refusal handling')
    for t,g in ((3,1),(1,3),(1,True)):
        invalid=[(('control','bad',1,0,t,g),(0,0,0),(0,)*61)]
        rejects('invalid_'+str(t)+'_'+str(g),lambda:list(st.run(invalid)))
    return dict(axis_triples=4913,delta_codes=129,weighted_integer_comparisons=387,
                peak_mass=1024,weight_bound=tab.bound,max_lane=st.lane,
                partial_pair_retained=True,unequal_mass_fallback=True,prefilter_false_positive_rejected=True,
                zero_input_conservative_hold=zero[0],malformed_rejected=failures)


if __name__=='__main__':
    print(json.dumps(tests(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'sources'),indent=2,sort_keys=True))

