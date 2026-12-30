"""Independent byte and mathematical reference for the 736 default FP64 calls.
No Desktop receiver, native code, transcendental calls or floating error norms.
"""
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
import csv, hashlib, json, sys, struct, zlib
def require(cond,why):
    if not cond: raise ValueError(why)
def digest(data):return hashlib.sha256(data).hexdigest()
def plan():
    for m in range(1,5):
        for b in (0,1,2,3,4,8,16,32,64,128,129,130,131):
            if m+b<=132:
                for k in (0,112,113,120):
                    for s in (0,1):
                        for v in (1,-1):yield m,b,k,s,v
def bf(*a):
    bb=b''
    for v in a:
        word=struct.pack('<f',v)
        require(word[:2]==bytes(2) and struct.unpack('<f',word)[0]==v,'BF16')
        bb+=word[2:]
    return bb.ljust(128,b'\0')
def verify_packet(raw,params):
    m,b,k,s,v=params
    common=s*2**26
    delta=2.**(56-k) if k else 0
    q=raw.read(256)
    require(q==struct.pack('<fff',256,2.**-56,common)+bytes(244),'Q')
    p=[raw.read(struct.unpack('<I',raw.read(4))[0]) for _ in range(8)]
    K=bf(256,0,common)*m+bf(0,delta,common)*b+bf(0,0,common)*(132-m-b)
    V=bf(1)*m+bf(v)*(132-m)
    require(p[0]==K[:512]+V[:512],'sink K or V')
    h=p[1]
    require(len(h)==832 and zlib.crc32(h[:828])==int.from_bytes(h[828:],'little'),'header')
    require(tuple(map(zlib.crc32,p[2:]))==struct.unpack_from('<6I',h,2),'CRCs')
    require(p[2]==(K[512:] if any(K[512:]) else bytes(12352)),'cold K')
    require(h[:2]==bytes([127,255]) and h[26:538]==struct.pack('<d',v)+bytes(504),'cold mean')
    require(list(map(len,p[3:]))==[4096,2048,2048,4096,4096],'part lengths')
    # Reconstruct each stored bit plane. Unit magnitude at exponent 127,
    # sign in bit 15. Zeros have exponent difference 127 with split fields.
    signs=0x8000 if v<0 else 0
    for j in range(16):
        first=128 if signs&(1<<(15-j)) else 0
        mask=( (1<<63)-1 if 0x7807&(1<<(15-j)) else 0 )
        row=((first<<56)|mask).to_bytes(8,'big')
        require(b''.join(p[3:])[j*1024:(j+1)*1024]==row*128,'cold V bits')
def verdict(h,z,B,v):
    # For either sign all gaps on nonmaxima exceed 65535. Since e>2,
    # their total numerator mass is less than 131*2^-65535. Thus for -1
    # the exact target is strictly in (1-2^-1000,1). Enlarge to closed.
    l=F(1) if v==1 else 1-F(1,1<<1000)
    u=F(1)
    ok=9*u<=10*z<=11*l
    require(ok or 10*z<9*l or 10*z>11*u,'undecided accuracy')
    contained=h-B<=l and h+B>=u
    require(contained or h+B<l or h-B>u,'undecided containment')
    return ok,contained
def predict(m,b,k,s,v,repair):
    # Causal model, separate from the exact answer. U is a Q112 unit.
    if not s:return None
    U=1<<112
    inverted=b if k>112 and not repair else 0
    low_sum=(m+inverted)*U
    high_sum=m*U+132-m
    def midpoint(a,c):
        lo=a*U//high_sum
        hi=(c*U+low_sum-1)//low_sum
        return (lo+hi)//2
    w=m*midpoint(U,U)+v*(inverted*midpoint(U,1)+(132-m-inverted)*midpoint(0,1))
    return float(F(w,U))
def main(path):
    meta=json.loads((path/'build.json').read_bytes())
    wire=path/'wire.bin'
    wire_hash=digest(wire.read_bytes())
    with wire.open('rb') as f:
        for p in plan():verify_packet(f,p)
        require(not f.read(1),'extra bytes')
    result={'wire_sha256':wire_hash,'packet_sets_checked':len(list(plan()))}
    observations={}
    for test in ('original','gap_only'):
        raw=(path/(test+'-O0.csv')).read_bytes()
        for opt in ('-O0','-O3'):
            key=test+opt
            require(raw==(path/(key+'.csv')).read_bytes(),'build diff')
            require(meta['runs'][key]['transcript']==digest(raw) and meta['runs'][key]['wire']==wire_hash,'identity')
        counts=Counter()
        observations[test]={}
        for params,row in zip(plan(),csv.DictReader(raw.decode().splitlines()),strict=True):
            m,b,k,s,v=params
            require(params==tuple(map(int,list(row.values())[:5])),'plan drift')
            require(row['ok']=='1' and int(row['status'])==2*s,'unexpected route')
            h,z,B=[F(float.fromhex(row[n]))for n in ('proxy','delivered','pre_bound')]
            require(B>=0,'negative budget')
            ok,sound=verdict(h,z,B,v)
            predicted=predict(*params,test=='gap_only')
            if predicted is not None:
                require(predicted==z,'Q112 explanation mismatch')
                counts['matched_Q112_reconstruction']+=1
            counts['delivered']+=1
            counts['accurate' if ok else 'wrong']+=1
            if not sound:counts['pre_bound_misses']+=1
            if ok and not sound:counts['accurate_but_pre_bound_missed']+=1
            if z<0:counts['sign_reversals']+=1
            if abs(z)>1:counts['outside_unit_range']+=1
            observations[test][params]=(ok,sound,z)
        result[test]=dict(counts)
    a,b=observations.values()
    result['paired']={'wrong_to_correct':sum(not a[p][0] and b[p][0] for p in a),
        'accurate_to_wrong':sum(a[p][0] and not b[p][0] for p in a),
        'accurate_result_changed':sum(a[p][0] and a[p][2]!=b[p][2] for p in a)}
    # Deliberately wrong value and an accurate result with an inadequate bound.
    require(verdict(F(5,4),F(5,4),0,1)==(False,False),'wrong control')
    require(verdict(F(13,12),F(13,12),0,1)==(True,False),'bound control')
    require(verdict(F(1),F(1),0,1)==(True,True),'exact control')
    result['controls']=3
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main(Path(sys.argv[1]))
