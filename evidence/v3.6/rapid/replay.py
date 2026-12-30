"""Scalar contraction and signed output cross checks. Offline, no numerical relabeling."""
import hashlib, json, sys, runpy
from pathlib import Path
from struct import pack, unpack_from

R=Path(__file__).resolve().parent
P=R.parent/'previous'/'compact'
legacy=runpy.run_path(str(P/'replay.py'))
primary=runpy.run_path(str(R/'rapid.py'))['get']
def h(x):return hashlib.sha256(x).digest()
def need(test,s):
    if not test:raise ValueError(s)
def reject(f,*args):
    try:f(*args)
    except ValueError:return
    raise ValueError('accepted negative control')

def load_span(blob,i):
    start=unpack_from('<H',blob,40+2*i)[0]
    flag=start//32768
    end=(unpack_from('<H',blob,42+2*i)[0]%32768) if i<95 else len(blob)-232
    return 2+2*(i<95)+flag+end-start%32768-4*flag

def verify(name,d):
    b=(P/(name+'.bin')).read_bytes()
    generation=bytes.fromhex(d['generation'])
    b=legacy['bind'](b,generation,bytes.fromhex(d['sha256']))
    source=R.parent/'previous'/('parent/paired' if name=='dev' else 'fresh/'+name)
    g,grids=legacy['source'](source)
    need(g==generation,'origin')
    n=old=more=maxb=yes=0
    sig=hashlib.sha256()
    for j in range(3072):
        i,q=divmod(j,32)
        e,ops=legacy['get'](b,j)
        y=primary(b,j)
        need(y==e==grids[i][q],('mismatch',name,j))
        sig.update(pack('>HB4H',j,int(y[0]=='YES'),*y[1]))
        reads=load_span(b,i)
        n+=reads;old+=ops[2];more+=reads>ops[2];maxb=max(maxb,reads)
        yes+=y[0]=='YES'
    need(old==d['logical_load_bytes_sum'] and yes==d['YES'],'meter')
    for bad in (-1,3072,False,1.0,'0'):reject(primary,b,bad)
    reject(legacy['bind'],b,generation,bytes(32))
    reject(legacy['bind'],b,bytes(32),h(b))
    reject(legacy['bind'],b[:-1]+bytes([b[-1]^1]),generation,h(b))
    return dict(YES=yes,IMPOSSIBLE=3072-yes,decisions=sig.hexdigest(),field_bytes=old,bulk_bytes=n,
        max_bulk=maxb,calls_with_more_bytes=more,controls=8)

def segment(m,k,n):
    # Return a low-to-high bit string and decoded values by direct recurrence.
    def little(x,b):
        need(0<=x<1<<b,'field')
        return ''.join(str((x>>i)&1) for i in range(b))
    text=little(n-1,5)+little(k,4)+little(m,2)
    if m==0:
        v=[0+((1<<k)-1 if j%2 else 0) for j in range(n)]
        return text+little(v[0],15)+''.join(little(x-v[0],k) for x in v),v
    if m==1:
        v=[16416];text+=little(v[0],15)
        for j in range(1,n):
            z=0 if k==0 else (1<<k)-1-(j%2==0)
            v.append(v[-1]+(z//2 if not z%2 else -(z//2+1)))
            text+=little(z,k)
    elif m==2:
        a,b=16384,16384-(k!=15)
        v=[a];text+=little(a,15)+little(b,15)
        for j in range(1,n-1):
            z=0 if k<2 else (1<<k)-2-(j%2==0)
            base=((n-1-j)*a+j*b+(n-1)//2)//(n-1)
            v.append(base+(z//2 if not z%2 else -(z//2+1)))
            text+=little(z,k)
        v.append(b)
    else:
        v=[16384,16384];text+=little(v[0],15)+little(v[1],15)
        for j in range(2,n):
            r=min(16000,(1<<k)//2-1) if k>=2 else 0
            s=[r,-r,-r,r][j%4]
            if k==1:s=-(j%2)
            v.append(2*v[-1]-v[-2]+s)
            text+=little(2*s if s>=0 else -1-2*s,k)
    need(len(v)==n and all(0<=t<32768 for t in v),('formed test',m,k,n))
    return text,v

def controls():
    count=maxspan=0
    # Codec coverage only. The synthetic masks are intentionally independent of words.
    for m in range(4):
        for k in range(16):
            for ns in [(32,),(2,30),(17,15),(2,)*16]:
                seg=[segment(m,k,n)for n in ns]
                code='1'+''.join(s for s,v in seg)
                col=[v for s,vals in seg for v in vals]
                raw=code*4
                payload=int(raw[::-1],2).to_bytes((len(raw)+7)//8,'little')
                if len(payload)>254:continue
                maxspan=max(maxspan,len(payload))
                tail=b'\0'*95
                table=pack('<H',32768)+b''.join(pack('<H',i+4+len(payload)) for i in range(95))
                blob=legacy['HEADER']+bytes(32)+table+b'\xaa'*4+payload+tail
                for j,x in enumerate(col):
                    word=x-16384 if x>=16384 else 49151-x
                    exp=('IMPOSSIBLE' if j%2 else 'YES',(word,)*4)
                    need(primary(blob,j)==legacy['get'](blob,j)[0]==exp,('artificial',m,k,j,ns))
                    count+=1
    need(maxspan==254,'span')
    return dict(max_covered_span=maxspan,addresses=count)

def main():
    need(h((R/'rapid.py').read_bytes()).hex()=='ecfb5c07f3ac069734c19cdf0cf44ecb9a3c1b006798a4a0fd3192393c99b173','reader')
    info=json.loads((P/'results.json').read_bytes())
    summary=dict(panels={p:verify(p,d) for p,d in info.items()},artificial=controls())
    data=(json.dumps(summary,indent=2,sort_keys=True)+'\n').encode()
    file=R/'check.json'
    if '--record' in sys.argv:
        with file.open('xb')as f:f.write(data)
    need(file.read_bytes()==data,'receipt')
    print('PASS',h(data).hex())
if __name__=='__main__':main()
