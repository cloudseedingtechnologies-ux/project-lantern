"""Additional challenges to a verified Desktop extraction. CPython 3.12+."""
import sys,struct,json,itertools
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_referee as mine
from check_referee import check,sha,TOP,W,S,MODES
read,_=mine.sources(sys.argv[1])
src=Path(sys.argv[2]).resolve()/'src'
for f in ('referee.py','linear.py'):
    check((src/f).read_bytes()==read('src/'+f),'source')
sys.path.insert(0,str(src))
import referee,linear
def exps():
    gaps=set([0,1,S>>113,(1<<16)*S-1,(1<<16)*S-(S>>113)])
    for k in [S//8,S,128*S,540*S,708*S+190*(S//256),708*S+191*(S//256),712*S,744*S,745*S,768*S,1024*S,2048*S,4096*S]:
        gaps.update([k-1,k,k+1])
    n1=n2=0
    for g in sorted(gaps):
        l,u=mine.expminus(g)
        for p in (128,256,512,1024,2048):
            a,b=referee.bound(g,p)
            check(a*W<=l*(1<<p)<=u*(1<<p)<=b*W,('polynomial',g,p));n1+=1
        for p in (64,128,320,768):
            a,b,r=linear.exponential(g,p)
            check(a*W<=l*(1<<(p+r))<=u*(1<<(p+r))<=b*W,('linear',g,p));n2+=1
    return dict(gaps=len(gaps),polynomial_enclosures=n1,linear_enclosures=n2)
def synthetic():
    counts=Counter();modeled=Counter()
    for axis,sign,perm in itertools.product((0,63),(-1,1),itertools.permutations([2**64,2**10,-2**64])):
        src=bytearray(33920)
        for t,w in enumerate(perm):
            b=struct.pack('<f',sign*w)
            check(not any(b[:2]),'BF16')
            i=128*(133+4+t)+2*axis
            src[i:i+2]=b[2:]
        box,host=mine.derive(src)
        a,b,d=box[axis]
        check(a==b and a*33==sign*256*mine.U*d,'non-associativity control')
        g=referee.group(src)
        for value in (0.0,7.75):
            v=[0.0]*64;v[axis]=value*sign
            z=struct.pack('<64d',*v)
            outcome='PASS' if value else 'FAIL'
            for mode in MODES:
                target=mine.vector(z,mode)
                check(mine.grade(box,target)==referee.decision(g,z,mode)['status']==linear.vote(g,z,mode)['status']==outcome,'reorder')
                counts[outcome]+=1
                modeled[outcome+' / '+mine.serial(host,target)['host']]+=1
    return dict(total=sum(counts.values()),verified=counts,exact_vs_serial=modeled)
def formats():
    cnt=Counter()
    for a,modes in [(0.,MODES),(-0.,MODES),(2**-133,MODES),(-2**-149,MODES[:2]),(2**-1074,MODES[:1]),
                    (1+2**-12,MODES[:2]),(1+2**-29,MODES[:1]),(2**128,MODES[:1]),(float('inf'),()),(float('nan'),())]:
        z=struct.pack('<64d',*([0.]*63+[a]))
        for m in MODES:
            for reader in [referee.decode,mine.vector]:
                try:reader(z,m)
                except (ValueError,OverflowError):valid=False
                else:valid=True
                check(valid==(m in modes),'precision class')
            cnt['representable' if valid else 'invalid']+=1
    return cnt
print(json.dumps(dict(intervals=exps(),reordering=synthetic(),format_checks=formats()),indent=2,sort_keys=True))
