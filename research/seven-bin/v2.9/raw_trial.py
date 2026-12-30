"""Generate calls and freeze the raw outputs before doing any scoring."""
from pathlib import Path
import sys,hashlib,json,importlib.util,lzma,csv
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root/'frozen')]
import policy,engine,final_arm,predicate
from parent.signed import data
from parent.prior import panel
def narrow_instance():
    # policy.proposal also checks the scale of its mass and midpoint separation.
    # Independent ablation instance, changing only those dimensional assertions.
    spec=importlib.util.spec_from_file_location('ablation963',root/'policy.py')
    alt=importlib.util.module_from_spec(spec);spec.loader.exec_module(alt)
    alt.S=1<<963
    return alt
alt=narrow_instance()
def guard(b,what):
    if not b:raise ArithmeticError(what)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode('ascii')
def pack(w):return ''.join('%04x'%a for a in w)
def unpack(s):return tuple(int(s[i:i+4],16)for i in range(0,len(s),4))
def pins(name):
    p=root/name
    for line in p.read_text().splitlines():
        h,n=line.split('  ',1)
        guard(sha((p.parent/n).read_bytes())==h,n)
def frozen():
    for n in ['FREEZE28','frozen/SHA256SUMS','LOCK29']:pins(n)
def engines():
    prev=(root/'frozen/evidence')
    atlas=engine.Atlas((prev/'atlas.bin').read_bytes())
    b=(prev/'final.bin').read_bytes()
    rom=(root/'evidence/signed.bin').read_bytes()
    guard(rom==policy.compile_rom(),'policy ROM')
    return atlas,b,rom
def desc(d):
    z,v,s,n,l,h,c=d
    return [pack(z),v,s,int(n),l,h,sha(encode(c))]
def test(state,T,r):
    atlas,b,rom=state
    bank,_,_=data(r,T)
    w,ok,m,work,tri,slots,it,aroute=atlas.evaluate(bank,T)
    z,yes,way,h=predicate.certify(bank,T,b)
    L=final_arm.lower_from_image(T,b)
    a0=alt.assess(bank,T,L,False,963,1<<32)
    a1=alt.assess(bank,T,L,True,963,1<<32)
    z0=policy.decide(bank,T,rom,False)
    z1=policy.decide(bank,T,rom)
    guard(a0[0]==a1[0]==z and z0[0]==z1[0],'same weights')
    return dict(atlas=[pack(w),int(ok),aroute,slots,it,sha(encode(m))],prefix=[pack(z),int(yes),way,sha(encode(h))],
           low=desc(a0),low_shift=desc(a1),wide=desc(z0),shift=desc(z1))
def trials():
    import challenge
    seed=bytes.fromhex((root/'SEED').read_text().strip())
    yield from challenge.cases(seed)
def prior():
    with lzma.open(root/'frozen/evidence/prefix.csv.xz','rt')as src:
        return {u['key'] for u in csv.DictReader(src)}
def run(dst):
    frozen();pins('DRAW')
    state=engines()
    hist=prior()
    seen=set();distinct=set()
    with (dst/'inputs.jsonl').open('xb')as gen,(dst/'raw.jsonl').open('xb')as raw:
        for i,(family,label,T,r) in enumerate(trials()):
            key=sha(panel.canonical(T,r));guard(key not in seen,'duplicate request')
            seen.add(key)
            bank,d,n=data(r,T)
            oriented=sha(encode([abs(T),d,n]))
            distinct.add(oriented)
            gen.write(encode([key,family,label,T,r,oriented,int(key in hist)])+b'\n')
            raw.write(encode([key,test(state,T,r)])+b'\n')
    with (dst/'RAW').open('x') as out:
        for f in ['inputs.jsonl','raw.jsonl']:print(sha((dst/f).read_bytes()),' '+f,file=out)
    print('orders',len(seen),'previous',len(seen&hist),'oriented',len(distinct))
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
