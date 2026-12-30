"""Second reader. No imports from the implementation, third-party libraries or online calls."""
import csv,json,lzma,struct
from collections import Counter
from hashlib import sha256
from math import comb
from pathlib import Path

def need(ok,*why):
    if not ok: raise ValueError(why)
def digest(b): return sha256(b).hexdigest()
def get(p): return json.loads(p.read_bytes())
def validate(g):
    need(len(g)==257 and sum(v[0] for v in g)==2048,'total')
    for n,a,b,c,d in g:
        need(0<=n<=2048 and max(abs(a),abs(b),abs(c),abs(d))<=128*n,'domain')
    return g

def folded(raw):
    need(type(raw)is bytes and len(raw)==20480,'wire')
    g=[[0]*5 for _ in range(257)]
    for row in struct.iter_unpack('<5h',raw):
        need(min(row)>=-128 and max(row)<=128,'range')
        v=g[row[0]+128]
        for j,x in enumerate((1,*row[1:])):v[j]+=x
    return validate(g)

# Binary text slices are intentional. This is an offline parser.
def expand(b): return format(int.from_bytes(b,'big'),f'0{len(b)*8}b')
def signed(s):return int(s,2)-((1<<len(s)) if s[0]=='1' else 0)

def words():
    # Derive canonical code ranges by length and multiplicity.
    length={n:41+5*n//6 for n in range(1,71)}
    start=2
    table=[]
    for l in range(9,100):
        start*=2
        group=[]
        for n in range(1,71):
            if length[n]!=l: continue
            end=start+(256*n+1)**4
            group.append((n,start,end))
            start=end
        if group: table.append((l,group))
        need(start<=2**l,'prefix capacity',l)
    return table,2**99-start
TABLE,SLACK=words()

def read3(b):
    need(type(b)is bytes and len(b)==1536,'Three size')
    raw=expand(b)
    g=[]
    i=0
    for _ in range(257):
        tag=int(raw[i:i+8],2)
        if tag==0:
            g.append([0]*5); i+=8
        elif tag==1:
            n=int(raw[i+8:i+20],2)
            need(71<=n<=2048,'escape')
            g.append([n]+[signed(raw[k:k+20])for k in range(i+20,i+100,20)])
            i+=100
        else:
            for l,group in TABLE:
                code=int(raw[i:i+l],2)
                if code>=group[-1][2]: continue
                n,base,_=next(t for t in group if code<t[2])
                need(base<=code,'rank')
                r=code-base
                a=256*n+1
                g.append([n]+[(r//a**k)%a-128*n for k in (3,2,1,0)])
                i+=l
                break
            else: raise ValueError('unassigned')
        need(i<=12243,'Three length')
    need('1' not in raw[i:],'Three tail')
    return validate(g),i

def targets(g,sg):
    live=set()
    def visit(m):
        if m<=1 or m in live:return
        live.add(m)
        visit(m//2);visit((m+1)//2)
    for k,r in enumerate(g,-128):
        if r[0]: visit(k*sg)
    return sorted(live)

def inspect(g):
    used=[r for r in g if r[0]]
    J=len(used);B=sum(r[0]>0 for r in g[:128])
    mask=prop=0
    prep=30720+257
    for j in range(1,5):
        if all(r[j]==0 for r in g):mask+=2**(j-1)
        total=sum(r[j] for r in g)
        if all(r[j]*2048==r[0]*total for r in g):prop+=2**(j-1)
        nz=next((i for i,r in enumerate(used,1)if r[j]),None)
        nonprop=next((i for i,r in enumerate(used,1)if r[j]*used[0][0]!=r[0]*used[0][j]),None)
        prep+=nz if nz else J+3
        prep+=5*nonprop if nonprop else 5*J+3
    plans=[targets(g,s) for s in (-1,1)]
    C=sum(map(len,plans))
    small=C-sum(128 in t for t in plans)
    need(small<=252,'low targets')
    return dict(mask=mask,prop=prop,plans=plans,keys=J,ops=C,
             setup_branch=prep+J+B+254+2*C,seal_extra_upper=514+J+3*C+2,
             increment=0 if mask==15 else 259+J+small)

def read4(b):
    need(type(b)is bytes and len(b)==15872 and not any(b[2048:]),'Four size or padding')
    raw=expand(b[:2048]);i=32
    lists=[]
    for byte in b[2:4]:
        count=byte%128
        need(count<=126,'plan length')
        end=i+7*count
        row=[int(raw[j:j+7],2)for j in range(i,end,7)]
        if byte>=128:row.append(128)
        lists.append(row);i=end
    g=[]
    for _ in range(257):
        need(i+4<=16178,'width overrun')
        w=int(raw[i:i+4],2);i+=4
        if w==0:
            g.append([0]*5)
            continue
        need(w<=12 and i+5*w+32<=16178 and raw[i]=='1','count width')
        n=int(raw[i:i+w],2)
        i+=w
        span=w+8
        g.append([n]+[signed(raw[i+k*span:i+(k+1)*span]) for k in range(4)])
        i+=4*span
    validate(g)
    a=inspect(g)
    need(lists==a['plans'],'wrong schedule')
    need(b[1]==a['prop']*16+a['mask'],'wrong masks')
    need(i<=16178 and b[0]==161+(i-1)//4096,'page count')
    need('1' not in raw[i:],'Four tail')
    return g,i,a

def verify(raw,three,four):
    g=folded(raw)
    a,m=read3(three)
    b,n,meta=read4(four)
    need(g==a==b,'physical mismatch')
    return m,n,meta

def count_states():
    # Finite differences of degree four followed by ordinary integer convolution.
    a=[(256*j+1)**4 for j in range(12)]
    for _ in range(5): a=[x-y for x,y in zip(a,[0]+a)]
    need(not any(a[5:]),'series degree')
    a=a[:5]
    powers=[1]
    for _ in range(257):
        r=[0]*(4+len(powers))
        for j,v in enumerate(a):
            for i,z in enumerate(powers):r[i+j]+=v*z
        powers=r
    # (1-x)^(-1285), coefficients descending from n=2048.
    k=comb(3332,1284)
    total=0
    for j,t in enumerate(powers):
        total+=k*t
        k,rem=divmod(k*(2048-j),3332-j)
        need(rem==0,'binomial')
    need(2**12114 < total < 2**12115,'group capacity')
    nonvary=(2049**255*1025**2)**4
    need(2**11300 < nonvary < 2**11301,'common denominator')
    return dict(numerator=a,distinct_group_counts=total,minimum_bits=(total-1).bit_length(),
                fixed_histogram_minimum=(nonvary-1).bit_length(),unused_prefixes_at_depth_99=SLACK)

def streams(base,batch):
    if batch=='post':
        f=base/'contacts'
        for c in get(f/'contacts.json'):
            for i,r in enumerate(c['rows']):
                label=c['name']+'_'+str(i)
                b=(f/(label+'.bin')).read_bytes()
                need(digest(b)==r['raw'],'post input')
                yield label,b,[c['q']]
        return
    f=base/batch
    with lzma.open(f/'raw.xz') as z:
        for c in get(f/'streams.json'):
            b=z.read(20480)
            need(digest(b)==c['raw'],'raw pin')
            yield c['name'],b,c['queries']
        need(not z.read(1),'extra raw')

def verify_saved(base,folder):
    p=base/folder
    ref=get(p/'receipt.json')
    cnt=Counter()
    need(ref['status']=='PASS' and ref['batch'] in ('new','old','post'),'batch')
    need(set(ref['files'])=={'packets.xz','ledger.csv'},'files')
    for k,h in ref['files'].items():need(digest((p/k).read_bytes())==h,'hash')
    with lzma.open(p/'packets.xz')as z,(p/'ledger.csv').open(newline='')as f:
        rows=csv.DictReader(f)
        for label,b,queries in streams(base,ref['batch']):
            t=z.read(1536);u=z.read(15872)
            x,y,m=verify(b,t,u)
            cnt['streams']+=1
            cnt['max_bits_three']=max(cnt['max_bits_three'],x)
            cnt['max_bits_four']=max(cnt['max_bits_four'],y)
            cnt['setup_branch']+=m['setup_branch']
            cnt['setup_four_extra_upper']+=m['seal_extra_upper']
            fields=dict(name=label,three=digest(t),four=digest(u),raw=digest(b))
            numbers={k:m[k] for k in ('keys','ops','setup_branch','seal_extra_upper')}
            numbers.update(three_bits=x,four_bits=y,pages=(1 if m['mask']==15 else u[0]-160))
            size=6+3*m['ops']+(101*m['keys']+7)//8
            numbers['old_pages']=1 if m['mask']==15 else (size+511)//512
            for q in queries:
                r=next(rows)
                need(all(r[k]==v for k,v in fields.items()),'identity')
                need(all(int(r[k])==v for k,v in numbers.items()) and int(r['q'])==q,'metadata')
                old,fee=int(r['old_credits']),int(r['credits'])
                need(fee==old+m['increment']<=24473 and 0<=old<=23705,'delta')
                cnt['calls']+=1
                cnt['pre_extra']+=m['increment']
                cnt['peak']=max(cnt['peak'],fee)
                for k in ['credits','old_credits','pages','old_pages']:cnt[k]+=int(r[k])
        need(next(rows,None)is None and not z.read(1),'extra archive data')
    need(all(ref['totals'][k]==v for k,v in cnt.items()),'totals')
    return dict(summary=dict(cnt),receipt=digest((p/'receipt.json').read_bytes()))

if __name__=='__main__':
    import sys
    root=Path(sys.argv[1])
    need(len(sys.argv)>2,'supply the records directory and at least one packet directory name')
    print(json.dumps({f:verify_saved(root,f) for f in sys.argv[2:]},sort_keys=True,indent=2))
