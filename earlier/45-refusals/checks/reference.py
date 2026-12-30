"""Independent representability proof for the 45 W142 wrong-to-refused rows.
Run python3 -IBS reference.py /path/to/replay/payload/results > reference.json
No router code is imported. All decisions use integers and exact rational numbers.
"""
import hashlib, json, struct, sys
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

PINS = {
    'cross/original.txt': 'e4105a76b5a448f59b0fe511899299e00cfa5ef49b4c654f326c50d9b68c6e2b',
    'cross/original_router.txt': '85e98a3520ac88ff29f911de2bccbb6238e41a12c43d12dcdf3431d9ebd11765',
    'cross/guard_defaults.txt': 'b295ce63f2bae2750b7bb3d368d5343c7d7be8fec8c3ab04ead699393ea40866',
    'cross/guard_router.txt': '90584210c8c4bc409339089af1870622c135b7ca639f61de0ae036bcd37b35ab',
    'replay/defaults.json': 'd47c4095f476997cdedf41bdc39bbafb0288d79db4855629ab4f5d146a8354f8',
    'replay/routes.json': 'cd920c0904ececb33317cc9dd88f6a72a51f1ceada53af6ca530b416fafd32dc',
    'cross/guard_defaults.json': '414ea6d34ce104d15c70d726dc9aa5156028c52a8f8aa3cbdbb4196cabb61abc',
    'cross/guard_router.json': 'c02721ca8dd1954a4beeda6232fae75166b9f465de0ad08d02d3fa59bfaed0bc'
}
MODES = {'FP64':(-1074,16),'FP32':(-149,8),'BF16':(-133,4)}
TAILS = {'positive_tail':(712,0,2**20), 'unit_tail':(712,0,1),
         'tail_708_threequarters':(708,Q(3,4),2**20), 'tail_709':(708,1,2**20),
         **{'tail_'+str(g):(g,0,2**20) for g in (720,744,768)}}

def check(ok, msg):
    if not ok: raise ValueError(msg)

def bounds(g,a):
    # 1-x <= exp(-x) <= 1/(1+x) for x = g/2^128 in [0,1).
    # Enclose each side on a fixed grid and square 128 times outwards.
    N,S = 1<<128, 1<<1408
    check(0<=g<N, 'gap')
    low,high = (N-g)*S//N, -((-N*S)//(N+g))
    for _ in range(128):
        low,high = low*low//S, -((-high*high)//S)
    check(0<low<=high and (high-low)*(1<<100)<low, 'exp bracket')
    return tuple(Q(a*t,131*S+t) for t in (low,high))

def expected_inputs(name):
    def bf(*entries):
        return b''.join(struct.pack('>f',float(x))[:2][::-1] for x in entries).ljust(128,b'\0')
    if name in TAILS:
        g,h,a=TAILS[name]
        q=struct.pack('<64f',1,int(h!=0),*([0]*62))
        hot=bf(-g,-h)+bytes(384)+bf(a)+bytes(384)
        return (132,1,4),q,hot,bytes(2),bytes(512),bytes(12288),bounds(Q(g+h),a)
    check(name=='sum_pair','case')
    # Equal first two keys cancel the only +/-2^65 coordinates. All V0=1.
    q=struct.pack('<64f',1,*([0]*63))
    hot=bytes(256)+bf(-2.**-120)+bytes(126*128)+bf(1,2**65)+bf(1,-2**65)+bf(1)*127
    planes=b''.join((b'\x7f'+b'\xff'*7)*128 if bit=='1' else bytes(1024) for bit in '0111100000000111')
    return (65537,511,4),q,hot,b'\x7f\xff',struct.pack('<d',1)+bytes(504),planes,(Q(1),Q(1))

def read(raw):
    rows,fixtures={},{}
    for line in raw.decode('ascii').splitlines():
        f=line.split(' ')
        if f[0]=='I':
            name=f[1]
            fixtures[name]=(tuple(map(int,f[2:5])),bytes.fromhex(f[5]),[])
        elif f[0]=='P':
            p=fixtures[name][2]
            check(len(p)==int(f[1]) and len(f[3])==2*int(f[2]),'packet length/order')
            p.append(bytes.fromhex(f[3]))
        elif f[0]=='R':
            key=(name,tuple(MODES)[int(f[1])],bool(int(f[2])))
            check(key not in rows,'duplicate row')
            rows[key]=(f[3]=='1',f[4],f[-1])
    return rows,fixtures

def round64(x):
    # Integer nearest-even, including subnormal cells.
    e=x.numerator.bit_length()-x.denominator.bit_length()
    if x<Q(2)**e: e-=1
    step=Q(2)**max(e-52,-1074)
    y=round(x/step)*step
    check(abs(y-x)<=step/2,'rounding')
    return y

def decide(lo,hi,mode):
    # Monotonicity implies that agreement of rounded endpoints fixes the word.
    check(0<lo<=hi, 'positive target')
    y=round64(lo)
    check(y==round64(hi), 'binary64 tie ambiguous')
    fp64=struct.pack('>d',float(y)).hex()
    check(Q(float(y))==y, 'word')
    unit=Q(2)**MODES[mode][0]
    if 11*hi<10*unit:
        # Any acceptable vector would need 0 < z[0] <= 1.1*hi < minpos.
        return dict(status='impossible',minpos_exponent=MODES[mode][0],
                    upper_in_minpos=str(11*hi/(10*unit)),nearest_fp64=fp64)
    check(mode=='FP64' or y==1,'unexpected mode')
    check(9*hi<=10*y<=11*lo,'10 percent')
    relative=max(abs(y/t-1) for t in (lo,hi))
    bits={'FP64':fp64,'FP32':'3f800000','BF16':'3f80'}[mode]
    return dict(status='possible',mode_bits=bits,nearest_fp64=fp64,
                worst_relative_bound=str(relative),approx_relative=float(relative))

def main(folder):
    files={k:(folder/k).read_bytes() for k in PINS}
    check(all(hashlib.sha256(v).hexdigest()==PINS[k] for k,v in files.items()),'inputs')
    answers,targets=[],{}
    for source,guard,prior,flag in [('original','defaults','defaults','selective'),
                                    ('original_router','router','routes','fallback')]:
        old,inputs=read(files['cross/'+source+'.txt'])
        new,after=read(files['cross/guard_'+guard+'.txt'])
        check(inputs==after and old.keys()==new.keys(),'input drift')
        a=json.loads(files['replay/'+prior+'.json'])['original']['rows']
        b=json.loads(files['cross/guard_'+guard+'.json'])['candidate']['rows']
        for key,x,z in zip(old,a,b,strict=True):
            n,m,f=key
            check(all((r['case'],r['mode'],r[flag])==key for r in (x,z)),'order')
            check((old[key][0],new[key][0])==(x['reported_ok'],z['reported_ok']),'accept flag')
            if (x['result'],z['result'])!=('FALSE ACCEPT','DECLINE'):continue
            check(old[key][0] and new[key]==(False,'3','-'),'transition')
            if n not in targets:
                hdr,q,p=inputs[n]
                meta,query,hot,tag,mean,planes,interval=expected_inputs(n)
                check((hdr,q,p[0],p[1][:2],p[1][26:538])==(meta,query,hot,tag,mean),'stored rows')
                check(len(p)==8 and p[2]==bytes(12352) and b''.join(p[3:])==planes,'cold rows')
                targets[n]=interval
            l,u=targets[n]
            v=struct.unpack('<64d',bytes.fromhex(old[key][-1]))
            check(not any(v[1:]) and (10*Q(v[0])<9*l or 10*Q(v[0])>11*u),'original inaccurate')
            answers.append(dict(case=n,mode=m,fallback=f,**decide(l,u,m)))
    check(len(answers)==45 and set(targets)==set(TAILS)|{'sum_pair'},'coverage')
    tally=Counter(x['status'] for x in answers)
    flags=Counter(str(int(x['fallback'])) for x in answers if x['status']=='possible')
    print(json.dumps(dict(input_sha256=PINS,reference_only=True,tolerance='1/10',counts=tally,
        possible_by_fallback=flags,oracle_intervals={k:list(map(str,v)) for k,v in targets.items()},
        rows=answers),sort_keys=True,indent=2))

if __name__=='__main__':main(Path(sys.argv[1]))
