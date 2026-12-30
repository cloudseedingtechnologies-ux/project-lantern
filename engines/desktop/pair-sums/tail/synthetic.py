"""All data generated in memory from independent synthetic seeds."""
from certified import D,np


def block(g):
    rng=np.random.Generator(np.random.PCG64(7011300+g))
    n=8196
    h=[1,1,2,1,2][g]
    def words(shape,lo,hi):
        b=rng.integers(0,256,size=shape,dtype=np.uint16)
        e=rng.integers(lo,hi+1,size=shape,dtype=np.uint16)
        return ((b&128)<<8)|(e<<7)|(b&127)
    q=words((h,64),*( (100,106) if g==1 else ((127,129) if g==3 else (121,124)) ))
    k=words((n,64),*( (125,128) if g==3 else (121,126) ))
    v=words((n,64),*( (112,131) if g==4 else (117,127) ))
    if g==2:
        k[1::2]=k[::2]
        v[1::2]=v[::2]^32768
        v[1]=v[0]
    return ('signed','low_scores','cancellation','peaked','mixed_magnitude')[g],q,k,v


def tail(n=8196):
    q=np.zeros((1,64),np.uint16);q[0,0]=0x3f80
    k=np.zeros((n,64),np.uint16);k[0,0]=0xc432   # -712
    v=np.zeros((n,64),np.uint16);v[0,0]=0x4980   # 2^20
    return 'positive_tail',q,k,v


def cases():
    def base(n=2):
        q=np.zeros(64,np.uint16);q[0]=0x3f80
        return q,np.zeros((n,64),np.uint16),np.zeros((n,64),np.uint16)
    q,k,v=base()
    yield 'all_zero',q,k,v,'PASS'
    q,k,v=base()
    v[:,0]=[1,0x8001]
    yield 'uniform_exact_cancellation',q,k,v,'PASS'
    q,k,v=base(4)
    k[:,0]=[0,0,0x3f80,0x3f80]
    v[:,0]=[0x7f7f,0xff7f,0x0001,0x8001]
    yield 'two_group_cancellation',q,k,v,'PASS'
    q,k,v=base()
    v[:,0]=1
    yield 'positive_min_subnormal',q,k,v,'PASS'
    q,k,v=base()
    v[:,0]=[0x8001,0x8000]
    yield 'half_negative_min_subnormal',q,k,v,'HOLD'
    q,k,v=base()
    v[:,0]=[0x3f80,0x3f81]
    v[:,1]=[0x3f81,0x3f82]
    v[:,2]=[0x007f,0x0080]
    yield 'ties_across_bins',q,k,v,'PASS'
    q,k,v=base(9)
    v[:,0]=1
    v[0,0]=2
    yield 'ten_percent_equal',q,k,v,'PASS'
    q,k,v=base(8)
    v[:,0]=1
    v[0,0]=2
    yield 'eleven_percent',q,k,v,'HOLD'
    q,k,v=base()
    q[0]=1;k[0,0]=1;v[:,0]=[0x3f80,0xbf80]
    yield 'nonzero_gap_2^-266',q,k,v,'HOLD'
    q,k,v=base()
    q[0]=0x7f7f;k[:,0]=[0x7f7f,0xff7f]
    v[:,0]=[0x3f80,0x7f7f]
    yield 'huge_gap_tiny_unknown_weight',q,k,v,'PASS'
    q,k,v=base()
    q[0]=0x7f7f;k[:,0]=[0x7f7f,0xff7f]
    v[:,0]=[0x3f80,0xbf80]
    yield 'huge_gap_bounded_values',q,k,v,'PASS'
    q,k,v=base()
    q[:3]=[0x7f7f,0x3f80,0x7f7f]
    k[0,:3]=[0x7f7f,0x3f80,0xff7f]
    v[0,0]=0x3f80
    yield 'wide_exact_cancellation_keeps_unit',q,k,v,'PASS'
    q,k,v=base()
    q[:3]=[0x7f7f,1,0x7f7f]
    k[0,:3]=[0x7f7f,1,0xff7f]
    v[:,0]=[0x3f80,0xbf80]
    yield 'extreme_cancellation_tiny_gap',q,k,v,'HOLD'
    for s in [0,0x8000]:
        _,qs,k,v=tail(132)
        v[0,0]|=s
        yield ('negative' if s else 'positive')+'_tail_712',qs[0],k,v,'HOLD'
    q,k,v=base(132)
    k[0,0]=0xc432
    yield 'negative_gap_zero_values',q,k,v,'PASS'
    for i,code in enumerate([0x41ff,0x4200,0x4201]):
        q,k,v=base()
        k[0,0]=code
        v[:,0]=[0x3f80,0xc000]
        yield ['below','at','above'][i]+'_cutoff',q,k,v,'PASS'
    q,k,v=base(3)
    q[0]=0x0080
    k[:,0]=[1,0x7f7f,0]
    v[:,0]=[1,0x7f7f,0x8001]
    yield 'wide_subnormal_and_maximum',q,k,v,'PASS'
    q,k,v=base(1024)
    k[1:,0]=0xc200
    v[:,0]=0x3f80
    v[1,0]=0x4a80
    yield 'resolution_retry',q,k,v,'PASS'

    q,k,v=base()
    k[1,0]=0xc432
    v[:,0]=[1,0x7f7f]
    yield 'subnormal_winner_tail_max_712',q,k,v,'PASS'
    for p in [190,191]:
        q,k,v=base(132)
        q[1]=0x3f80
        k[0,:2]=[0xc431,0xbf00+p-128]
        v[0,0]=0x4980
        yield 'positive_708_plus_'+str(p)+'_over_256',q,k,v,'HOLD'
    q,k,v=base()
    q[:]=0x3f7f
    q[-1]=0x357f
    k[0]=q
    k[1]=q^32768
    v[:,:]=0x7f7f
    yield 'int64_span_limit',q,k,v,'PASS'


def fuzz():
    r=np.random.Generator(np.random.PCG64(7011311))
    for j in range(8):
        def finite(shape):
            return r.integers(0,0x7f80,size=shape,dtype=np.uint16)|(r.integers(0,2,size=shape,dtype=np.uint16)<<15)
        n=3+3*j
        yield f'wide_{j}',finite((64,)),finite((n,64)),finite((n,64)),None
