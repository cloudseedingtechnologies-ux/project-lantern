"""Source-only countermodel for the single-maximum Tier 1B mass diagnostic.
Run with python3 -IBS mass.py EXTRACTED_RESUME_1 FRESH_OUTPUT.
Reads pinned capture as data. No archived executable or Python source is run.
"""
import csv, hashlib, io, json, math, struct, sys, zipfile
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import cache
from pathlib import Path

D = 1 << 112
PIN = 'bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279'
def sha(b): return hashlib.sha256(b).hexdigest()
def need(t):
    if not t: raise ValueError('Unexpected archived data or arithmetic discrepancy')
def hx(x): return bytes.fromhex(x.decode('ascii'))
def dy(e): return F(2)**e
def lg(x): return x.numerator.bit_length() - x.denominator.bit_length()  # positive dyadics
def up(x, root=False):
    """Binary64 RNE then two successors, exactly on the positive normal range used here."""
    if not x: return F(0)
    e = lg(x)//2 if root else lg(x)
    u = dy(e-52)
    if root:
        a = x/(u*u)
        m = math.isqrt(int(a))
        d = 4*a-(2*m+1)**2
        m += int(d>0 or (not d and m%2))
    else:
        m = round(x/u)
    need(1 << 52 <= m <= 1 << 53 and -1022 <= e < 1023)
    return m*u + (4 if m == 1 << 53 else 2)*u

@cache
def charged(axis, x):
    # 397:119-155, 407:1185-1194. Zero terms AFTER the active axis still add two ULPs.
    z = up(x*x)
    for _ in range(64-axis): z=up(z)
    return up(z, root=True)

@cache
def bweight(axis, t):
    # Midpoint radii independent of the order of the flag read for these rows.
    norm=charged(axis,F(1))
    pieces = {r:up(up(up(F(r))/D)*norm) for r in (1,66)}
    z=F(0)
    for j in range(132): z=up(z + pieces[66 if j==t else 1])
    return z

def le(x):
    # Every input here is an exactly representable normal or zero.
    need(F(float(x))==x)
    return struct.pack('<d',float(x))

@cache
def budget(axis, t, err):
    w, a = bweight(axis,t), charged(axis,err)
    return b''.join(map(le,[0,w,0,a,0,up(up(w)+up(a))]))

def widths():
    # 407:1136-1145. A sole maximum of [D,D], 131 others of [0,1].
    def one(low,high):
        lo=low*D//(D+131)
        hi, rem=divmod(high*D,D)
        need(rem==0)
        return [((hi+early+lo)//2, (hi+early-lo+1)//2) for early in [0,1]]
    need(one(D,D)==[(D-66,66),(D-65,66)] and one(0,1)==[(0,1),(1,1)])
    return one(D,D), one(0,1)

def histories():
    primary, others=widths()
    rows=[]
    for e in [0,1]:
        for n in range(132):
            total=primary[e][0] + n*others[1][0]
            opposite=primary[e][0] - n*others[1][0]
            for dot in (total,opposite):
                need(abs(dot-D)<1<<58)  # strict interior of both halves at 1 in all three formats
            rows.append((e,n,total-D,D-opposite,math.comb(131,n)))
    need(sum(r[-1] for r in rows)==1<<132)
    need(sum(r[-1] for r in rows if r[2]==0)==math.comb(132,66))
    need({r[2] for r in rows}==set(range(-66,67)))
    need({(r[2],r[3]) for r in rows if r[3] in [130,132]}=={(0,130),(-2,130),(0,132),(2,132)})
    return rows

@cache
def bf(w):
    need((w>>7)&255 != 255)
    return F(struct.unpack('<f',struct.pack('<I',w<<16))[0])

def frame(b):
    tensor=hx(b[0][3])
    words=struct.unpack('<16960H',tensor)
    need(hx(b[0][2])==struct.pack('<64I',*(x<<16 for x in words[:64])))
    q=[(j,bf(x)) for j,x in enumerate(words[:64]) if x&32767]
    dot=[sum((a*bf(words[64*(1+t)+j]) for j,a in q),F(0)) for t in range(132)]
    mx=max(dot)
    if dot.count(mx)!=1: return
    gaps=[(mx-d)*D for d in dot]
    if not set(gaps)<={0,(1<<128)-1,1<<128}: return
    t=dot.index(mx)
    pk=[hx(r[4]) for r in b[1:5]]
    need(pk[0][:512]+pk[2]==tensor[128:133*128] and pk[0][512:]==tensor[133*128:137*128])
    v=words[133*64:]
    axes={j%64 for j,x in enumerate(v) if x&32767}
    need(len(axes)==1)
    axis,=axes
    a=[bf(x) for x in v[axis::64]]
    need({abs(x) for x in a}=={1})
    opp=len(set(a))==2
    need(a.count(a[t])==(1 if opp else 132))
    lv=int(b[9][11])
    need(lv in (0,4))
    mean=struct.unpack_from('<64d',pk[1],26)
    tab=struct.unpack_from('<16d',pk[1],538)
    need(set(tab)<={-1.,0.,1.})
    for j in range(64):
        cold=[bf(x) for x in v[256+j::64]]
        need(sum(cold)==F(mean[j])*128)
        if lv==0:
            need(set(cold)=={mean[j]})
        else:
            # Prefix 4-bit code planes, MSB first. Decoded means then equal stored column means.
            p=pk[3]
            for pos,val in enumerate(cold):
                k=64*pos+j
                nib=sum(((p[u*1024+k//8]>>(7-k%8))&1)<<(3-u) for u in range(4))
                need(tab[nib]==val)
    return (sha(tensor[:133*128]),t,axis,lv,opp,a[t])

def analyze(archive, out):
    pin={'rc1.zip':sha(archive.read_bytes())}
    need(pin['rc1.zip']==PIN)
    z=zipfile.ZipFile(archive)
    def member(name):return z.read(archive.stem+'/'+name)
    meta=json.loads(member('evidence/capture.json'))
    c=member('evidence/412_Lantern_W142_Carbon_V72_Research_Package.zip')
    pin['412.zip']=sha(c)
    need(pin['412.zip']==meta['archive'])
    with zipfile.ZipFile(io.BytesIO(c)) as nested:
        for s in ['397','407']:
            name,=[p for p in nested.namelist() if Path(p).name.startswith(s+'_')]
            pin[s]=sha(nested.read(name))
            need(pin[s]==meta['header_sha256'][Path(name).name])
    pin['probe.cpp']=sha(member('probe.cpp'))
    need(pin['probe.cpp']==meta['observer_sha256'])
    hist=histories()
    rows={}
    pairs=defaultdict(list)
    hasher=hashlib.sha256()
    with z.open(archive.stem+'/evidence/raw.txt') as raw:
        for i in range(618):
            block=[raw.readline() for _ in range(19)]
            hasher.update(b''.join(block))
            b=[r.split() for r in block]
            need(all(int(r[1])==i for r in b))
            if not any(r[5]==b'2' for r in b[9:15]): continue
            shape=frame(b)
            if shape is None: continue
            qk,t,axis,lv,opp,sgn=shape
            want=bytes(8*axis)+le(sgn)+bytes(8*(63-axis))
            for mode in range(3):
                j=9+mode*2
                r=b[j]
                n=3+int(lv==4)
                need(r[0]==b'R' and tuple(map(int,r[2:16]))==(mode,1,1,2,0,0,1,0,lv,lv,0,0,n,18240+4096*(n-3)))
                need(hx(r[16])==bytes([1]*n+[0]*(8-n)) and hx(r[18])==bytes(8))
                need(hx(r[19])==hx(r[20])==want)
                expect=budget(axis,t,dy(-54))
                need(hx(r[17])==expect)
                # A zero charge or an upper-binade charge would be observable.
                need(len({expect,budget(axis,t,F(0)),budget(axis,t,dy(-53))})==3)
                support=[u for u in hist if (u[3]>0 if opp else u[2]<0)]
                masses={u[2] for u in support}
                need(masses==set(range(-66,67 if opp else 0)))
                rows[i,mode]=dict(index=i,mode=('FP64','FP32','BF16')[mode],maximum=t,axis=axis,
                    level=lv,opposite=int(opp),qk=qk,raw_sha256=sha(block[j]),charge_hex_le=expect[24:32].hex(),
                    mass_min_offset=min(masses),mass_max_offset=max(masses),states=len(support),
                    unit_states=sum(x[2]==0 for x in support))
                pairs[qk,mode].append((i,mode))
        need(raw.read()==b'')
    pin['raw.txt']=hasher.hexdigest()
    need(pin['raw.txt']==meta['raw_sha256'])
    levels=Counter()
    for keys in pairs.values():
        same,opp=([k for k in keys if rows[k]['opposite']==o] for o in [0,1])
        need(len(same)==len(opp)>0)
        for a,b in zip(same,opp):
            levels[rows[a]['level'],rows[b]['level']]+=1
            for x,y in ((a,b),(b,a)):
                need(rows[x]['maximum']==rows[y]['maximum'])
                rows[x]['opposite_partner_index']=y[0]
    need(len(rows)==144 and levels=={(0,0):24,(0,4):48} and len(pairs)==54)
    report=dict(inputs=pin,Q112_denominator=D,source_only=True,calls=len(rows),same_sign_nonunit=72,
        opposite_sign_unit_and_nonunit_compatible=72,paired_query_key_mode_switch_groups=len(pairs),
        same_level_pairs=levels[0,0],different_level_pairs=levels[0,4],order_assignments_per_opposite=2**132,
        unit_order_assignments_per_opposite=math.comb(132,66),uncharged_and_upper_binade_controls=2*len(rows),
        exact_dot_collisions=[dict(e=e,n=n,mass_offset=m,dot_deficit=d) for e,n,m,d,_ in hist if d in [130,132]])
    out.mkdir(mode=0o700)
    with (out/'pairs.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(next(iter(rows.values()))),lineterminator='\n')
        w.writeheader()
        w.writerows(rows.values())
    with (out/'source-only.json').open('x') as f: f.write(json.dumps(report,indent=2,sort_keys=True)+'\n')

if __name__=='__main__':
    analyze(Path(sys.argv[1])/'inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip',Path(sys.argv[2]))
