"""Frozen synthetic wire requests for the original 408 command. Pure stdlib."""
from pathlib import Path
import struct,hashlib,subprocess,json,math
from fractions import Fraction as F

PIN='60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd'
def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok: raise ValueError(msg)
def freeze():
    jobs={}
    def add(name,kind,n=32804,p=256,fmt=0,gaps=None):
        jobs[name]=dict(kind=kind,n=n,p=p,fmt=fmt,gaps=gaps or [])
    add('01_plain','plain')
    add('02_null_key','null')
    add('03_bounded','bounded')
    add('04_pair','gap',gaps=[40])
    for tag,n in [('05',32767),('06',32768),('07',32769),('08',32804)]:
        add(tag+'_edge','gap',n,255,gaps=[30,36,40,48])
    add('09_layout','gap',gaps=[30,36,40,48])
    add('10_fp32','gap',fmt=1,gaps=[30,36,40,48])
    add('11_bf16','gap',fmt=2,gaps=[30,36,40,48])
    add('12_reverse','rev',gaps=[40])
    add('13_tied','tie')
    add('14_lowmass','low',gaps=[40])
    add('15_before','null',65536,511)
    add('16_wrapped','null',65538,511)
    add('17_long','null',65572,512)
    add('18_longplain','plain',65572,512)
    add('19_cold','cold',gaps=[40])
    add('20_quiet','quiet')
    return jobs
def wire(j):
    n,p,fmt,case=[j[k] for k in ('n','p','fmt','kind')]
    h=max(1,len(j['gaps']))
    need(n>=4+p*128 and 1<=p<=1024 and 1<=h<=16,'geometry')
    # One job, four sink rows. Header flags are the shipped defaults, except the two named output format tests.
    head=struct.pack('<2I14i',0x57313431,1,n,4,p,h,4,0,1,1,1,1,1,fmt,0,0)+bytes(4*p)+struct.pack('<6d',.1,1.,4.,0.,1.5,.035)
    k=bytearray(n*256);v=bytearray(n*256);q=bytearray(h*256)
    def row(dest,i,*xs):
        for c,x in enumerate(xs):
            raw=struct.pack('<f',x)
            need(raw[:2]==bytes(2) and struct.unpack('<f',raw)[0]==x,'BF16 representability')
            dest[i*256+c*4:i*256+c*4+4]=raw
    if case in ('plain','null','bounded','quiet'):
        a=2.**-50 if case in ('bounded','quiet') else 1.
        v=bytearray((struct.pack('<f',a)+bytes(252))*n)
        # Put the fourth coordinate on both controls. Only the first key changes in plain -> null.
        s=2.**26 if case in ('null','plain') else 0.
        row(q,0,s,s,s,1)
        row(k,n-1,0,0,0,-1)
        if case=='null':row(k,0,s,s,-2*s)
        if case=='bounded':
            row(v,0,a,1);row(v,1,a,-1)
    elif case in ('gap','rev','tie','low','cold'):
        i=4 if case=='cold' else 0
        row(v,i,1);row(v,i+1,-1)
        g=j['gaps'] or [40]
        keypower=18 if len(g)>1 else g[0]
        for ix,b in enumerate(g):row(q,ix,2.**(keypower-b))
        if case!='tie':row(k,i if case=='rev' else i+1,-2.**(-keypower))
        if case=='low':
            # 16384 inactive-value positions receive logit -1. Same length, smaller denominator.
            k[4*256:(4+16384)*256]=(struct.pack('<f',-1)+bytes(252))*16384
    else:raise ValueError(case)
    return b''.join([head,k,v,q])
def parse(b,j):
    p=j['p'];h=max(1,len(j['gaps']))
    need(len(b)==152+4*p+512*h+16+44*h,'wrong record length')
    need(struct.unpack_from('<2I',b)==(0x5637324F,1),'bad job count or signature')
    hdr=struct.unpack_from('<20i',b,8)
    need(hdr[0] in (0,1) and hdr[-2:]==(p,h),'geometry or ok flag')
    ok=bool(hdr[0]);ledger=struct.unpack_from('<8Q',b,88)
    bits=struct.unpack_from('<%di'%p,b,152)
    base=152+4*p
    counts=list(struct.unpack_from('<4i',b,base+512*h))
    rows=[]
    for ix in range(h):
        z=struct.unpack_from('<64d',b,base+512*ix)
        status,*budget=struct.unpack_from('<i5d',b,base+512*h+16+44*ix)
        need(status in range(5) and all(math.isfinite(y) for y in z),'status or finite')
        if ok:
            need(all(y==0 for y in z[1:]),'unexpected orthogonal component')
            need(status<=2 and all(math.isfinite(y) and y>=0 for y in budget),'invalid delivered record')
        rows.append(dict(head=ix,status=status,budget=budget,z=z[0] if ok else None,
                         z_hex=z[0].hex() if ok else None,vector_sha256=sha(b[base+512*ix:base+512*(ix+1)]) if ok else None))
    if ok:need(counts==[sum(x['status']==i for x in rows) for i in range(4)],'counter disagreement')
    return dict(ok=ok,tiers=counts,box01=bool(hdr[3]),extra=hdr[5],wire_V_bytes=ledger[4],
                final_bits=sorted(set(bits)) if ok else None,heads=rows)
def execute(exe,js,folder):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        for tag,j in js.items():
            inp=wire(j)
            src=Path(td)/'request.bin'
            dst=Path(td)/(tag+'.out')
            src.write_bytes(inp)
            subprocess.run([str(Path(exe).resolve()),'--eval-batch-v72',str(src),str(dst)],check=True)
            raw=dst.read_bytes();ans=parse(raw,j)
            (folder/(tag+'.bin')).write_bytes(raw)
            print(folder.name,tag,ans['ok'],ans['tiers'],[a['z'] for a in ans['heads']],flush=True)
