"""Compact resident response capsule. Offline encoder and single-lookup simulation."""
from pathlib import Path
from hashlib import sha256
import csv,sys,json,struct,collections
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'parent/paired'))
import word60
Q=list(range(-16,0))+list(range(1,17))
LIMIT=10624
SCRATCH=1024
HEADER=b'CR35'+struct.pack('<HH',96,32)
LOCK='52dbff2e1ef6fb1a9c1f863db351ba54f052333acd6efceccb32cd8e57d6abf2'
def h(b):return sha256(b).digest()
def need(x,t):
    if not x: raise ValueError(t)
def zig(x):return 2*x if x>=0 else -1-2*x
def inv(n):return (n>>1)^-(n&1)
def code(w):return 49151-w if w&32768 else 16384+w
def word(y):
    need(0<=y<32768,'lane bound')
    return 49151-y if y<16384 else y-16384
def chord(a,b,s,n):return (a*(n-s)+b*s+n//2)//n
def source(path):
    origins=list(csv.DictReader((path/'costs.csv').read_text().splitlines()))
    rows=list(csv.DictReader((path/'calls.csv').read_text().splitlines()))
    pairs={(r['name'],int(r['q'])):(r['result'],tuple(int(x,16)for x in r['words'].split()))for r in rows}
    need(len(set(x['raw']for x in origins))==len(origins)==96 and len(pairs)==len(rows)==3072,'source')
    d=sha256(b'EE35/CR35/DuetLocal/2048/512/128/epsilon=1/10/BF16-RNE\0'+struct.pack('32b',*Q))
    tables=[]
    for i,r in enumerate(origins):
        raw,packet=(bytes.fromhex(r[k])for k in ('raw','packet'))
        need(len(raw)==len(packet)==32,'identity')
        d.update(bytes([i])+raw+packet)
        table=[pairs[r['name'],q]for q in Q]
        for a,b in table:
            need(a in ('YES','IMPOSSIBLE'),'domain')
            word60._slot(a,b)
        tables.append(table)
    return d.digest(),tables

class Put:
    def __init__(self):self.n=0;self.v=0
    def add(self,x,k):
        need(0<=x<1<<k,'encoder overflow')
        self.v|=x<<self.n;self.n+=k
    def data(self):return self.v.to_bytes((self.n+7)//8,'little')
def solve(v):
    # Length-only DP. Use endpoint rounding and integer signed differences.
    d1=[0]+[zig(y-x).bit_length() for x,y in zip(v,v[1:])]
    d2=[0,0]+[zig(t-2*y+x).bit_length()for x,y,t in zip(v,v[1:],v[2:])]
    cost=[(0,0)]
    for j in range(1,33):
        low,high=32768,-1
        best=(10**9,);k1=k3=0
        for i in range(j-1,-1,-1):
            n=j-i;a=v[i];b=v[j-1];m,l=cost[i][:2]
            low=min(low,a);high=max(high,a)
            k0=(high-low).bit_length()
            if n>=2:k1=max(k1,d1[i+1])
            if n>=3:k3=max(k3,d2[i+2])
            best=min(best,(m+26+n*k0,l+1,0,i,k0))
            if k1<=15:best=min(best,(m+26+(n-1)*k1,l+1,1,i,k1))
            if n>=2:
                if k3<=15:best=min(best,(m+41+(n-2)*k3,l+1,3,i,k3))
                if m+41<=best[0]:
                    k2=0
                    for t in range(1,n-1):
                        k2=max(k2,zig(v[i+t]-chord(a,b,t,n-1)).bit_length())
                        if k2>15 or m+41+(n-2)*k2>best[0]:break
                    if k2<=15:best=min(best,(m+41+(n-2)*k2,l+1,2,i,k2))
        cost.append(best)
    j=32;segments=[]
    while j:
        _,_,mode,i,k=cost[j]
        segments.append((i,j,mode,k));j=i
    return cost[-1][0],segments[::-1]
def write_lane(v,p,stats):
    if all(y==16384 for y in v):
        p.add(0,1);stats['positive_zero']+=1;return
    p.add(1,1)
    b,segments=solve(v);start=p.n
    for i,j,mode,k in segments:
        col=v[i:j];n=j-i
        p.add(n-1,5);p.add(k,4);p.add(mode,2)
        stats['mode'+str(mode)]+=1
        if mode==0:
            a=min(col);p.add(a,15)
            for y in col:p.add(y-a,k)
        elif mode==1:
            p.add(col[0],15)
            for x,y in zip(col,col[1:]):p.add(zig(y-x),k)
        elif mode==2:
            a,b0=col[0],col[-1]
            p.add(a,15);p.add(b0,15)
            for t in range(1,n-1):p.add(zig(col[t]-chord(a,b0,t,n-1)),k)
        else:
            p.add(col[0],15);p.add(col[1],15)
            for x,y,t in zip(col,col[1:],col[2:]):p.add(zig(t-2*y+x),k)
    need(p.n-start==b,'exact DP cost')
def encode(gen,tables):
    d=bytearray();body=bytearray();stats=collections.Counter()
    for rows in tables:
        mask=sum((a=='IMPOSSIBLE')<<i for i,(a,b)in enumerate(rows))
        need(len(body)<32768,'offset')
        d.extend(struct.pack('<H',len(body)+(32768 if mask else 0)))
        if mask:body.extend(struct.pack('<I',mask));stats['masks']+=1
        p=Put()
        for v in zip(*(t[1] for t in rows)):write_lane(list(map(code,v)),p,stats)
        stats['pad_bits']+=-p.n%8;body.extend(p.data())
    blob=HEADER+gen+bytes(d)+bytes(body)
    return blob,stats

class Get:
    def __init__(self,blob,start,end):
        self.b=blob;self.ptr=start*8;self.end=end*8;self.heads=self.steps=self.reads=0
    def grab(self,k):
        need(self.ptr+k<=self.end and k<=15,'field width')
        if not k:return 0
        off=self.ptr//8;sh=self.ptr%8;n=(sh+k+7)//8
        val=int.from_bytes(self.b[off:off+n],'little');self.reads+=n
        self.ptr+=k
        return (val>>sh)&((1<<k)-1)
    def lane(self,target):
        if not self.grab(1):return 0
        old=0;result=None
        while old<32:
            n=self.grab(5)+1;k=self.grab(4);m=self.grab(2);self.heads+=1
            need(old+n<=32 and (m<2 or n>=2),'bounds')
            end=self.ptr+15*(1+(m>=2))+k*(n-(0,1,2,2)[m])
            need(end<=self.end,'segment')
            if old<=target<old+n:
                t=target-old;a=self.grab(15)
                if m==0:
                    self.ptr+=t*k;v=a+self.grab(k);self.steps+=1
                elif m==1:
                    v=a
                    for _ in range(t):v+=inv(self.grab(k));self.steps+=1
                elif m==2:
                    b=self.grab(15)
                    if t in (0,n-1):v=a if not t else b
                    else:
                        self.ptr+=(t-1)*k
                        v=chord(a,b,t,n-1)+inv(self.grab(k));self.steps+=1
                else:
                    b=self.grab(15)
                    for _ in range(1,t):a,b=b,2*b-a+inv(self.grab(k));self.steps+=1
                    v=a if not t else b
                result=word(v)
            self.ptr=end;old+=n
        need(result is not None,'locator')
        return result
def bind(blob,generation,pin):
    need(type(blob) is bytes and len(blob)>232 and blob[:8]==HEADER and h(blob)==pin and blob[8:40]==generation,'binding')
    return blob
def get(blob,addr):
    need(0<=addr<3072,'index')
    i,q=divmod(addr,32)
    start=struct.unpack_from('<H',blob,40+2*i)[0]
    end=(232+(struct.unpack_from('<H',blob,42+2*i)[0]&32767)) if i<95 else len(blob)
    mask=start>>15;start=232+(start&32767)
    need(232<=start<end<=len(blob),'directory')
    no=(blob[start+q//8]>>(q%8))&1 if mask else 0
    g=Get(blob,start+4*mask,end)
    words=tuple(g.lane(q) for _ in range(4))
    need(g.end-g.ptr<8 and g.grab(g.end-g.ptr)==0,'padding')
    result=('IMPOSSIBLE' if no else 'YES',words)
    return result,(g.heads,g.steps,g.reads+2+2*(i<95)+mask)
def audit(path):
    gen,tables=source(path)
    blob,stats=encode(gen,tables);pin=h(blob)
    data=bind(blob,gen,pin)
    for j in [0,8,40,232,len(blob)-1,-1,-2]:
        z=bytearray(blob);g=bytearray(gen);p=bytearray(pin)
        if j==-1:g[0]^=1
        elif j==-2:p[0]^=1
        else:z[j]^=1
        try:bind(bytes(z),bytes(g),bytes(p))
        except ValueError:pass
        else:raise ValueError('control')
    events=[];cnt=collections.Counter()
    for i in range(3072):
        r,a=get(data,i);events.append(a)
        need(r==tables[i//32][i%32] and word60._read(word60._slot(*r))==r,'word match')
        cnt[r[0]]+=1
    for k,col in zip(('headers','residuals','logical_load_bytes'),zip(*events)):
        stats[k+'_max']=max(col);stats[k+'_sum']=sum(col)
    return dict(generation=gen.hex(),sha256=pin.hex(),wire=len(blob),trusted_pin=32,scratch=SCRATCH,
                reserved=len(blob)+32+SCRATCH,room=LIMIT-len(blob)-32-SCRATCH,
                fits=len(blob)+32+SCRATCH<=LIMIT,controls=7,**cnt,**stats),blob
def main():
    need(h((R/'PLAN.md').read_bytes()).hex()==LOCK,'method')
    results={}
    for tag in ('dev','new1','new2','new3'):
        path=R.parent/'parent/paired' if tag=='dev' else R.parent/'fresh'/tag
        res,b=audit(path);results[tag]=res
        p=R/(tag+'.bin')
        print(tag,res['reserved'],res['YES'],res['IMPOSSIBLE'],flush=True)
        if '--write' in sys.argv:
            with p.open('xb')as f:f.write(b)
        need(p.read_bytes()==b,'wire')
    file=R/'results.json';b=(json.dumps(results,sort_keys=True,indent=2)+'\n').encode()
    if '--write' in sys.argv:
        with file.open('xb') as f:f.write(b)
    need(file.read_bytes()==b,'receipt')
if __name__=='__main__':main()
