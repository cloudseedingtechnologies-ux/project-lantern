"""No-index control, same occupancy, 60 bits per computed result. No prefetch."""
from pathlib import Path
import struct,sys,hashlib,csv,gzip,time,json,io
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import bench, study as S, word60 as W
from study import E,need,Q
class Flat:
    def __init__(self,u,b,p,m):
        need(b==1 and p=='flat','schema')
        self.tag=struct.pack('<4sBBBB32s',b'E31F',1,0,0,E.methods.index(m),u)
        self.image=self.tag+bytes(4)
        self.root=hashlib.sha256(self.image).digest()
    def step(self,q,compute):
        v=self.image
        need(v[:40]==self.tag and hashlib.sha256(v).digest()==self.root,'hash')
        mask=int.from_bytes(v[40:44],'little')
        need(len(v)==44+(60*mask.bit_count()+7)//8,'length')
        i=Q.index(q);j=1<<i
        pos=(mask&(j-1)).bit_count()*60
        def read(a):
            k=44+(pos>>3)
            return W._read((int.from_bytes(a[k:k+8],'little')>>(pos&7))&W.MASK)
        if mask&j:return read(v),()
        out=compute(q)
        z=W._slot(*out)
        n=int.from_bytes(v[44:],'little')
        shift=((n>>pos)<<60)|z
        bits=(shift<<pos)|(n&((1<<pos)-1))
        new=self.tag+struct.pack('<I',mask|j)+bits.to_bytes((60*(mask.bit_count()+1)+7)//8,'little')
        need(read(new)==out,'flat reopen')
        self.image=new;self.root=hashlib.sha256(new).digest()
        return out,()
def run():
    rows=list(E.inputs())
    truth=E.truth()
    # Replace the Cache constructor in a new test function's globals only.
    import types
    test=types.FunctionType(bench.test.__code__,dict(vars(bench),C=types.SimpleNamespace(Cache=Flat,SIZES=S.C.SIZES)),argdefs=(False,))
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('rep name method order init setup reader rest total wall peak h1 h2 h4 h8 h16 h32'.split())
    for rep in range(3):
        for i,t in enumerate(rows if rep!=1 else rows[::-1]):
            for order in S.ORDERS:
                for m in E.methods[::(-1)**((rep+i)%2)]:
                    ans,ts=test(m,1,'flat',order,t)
                    need(ans==[truth[t[2]][q] for q in S.seq(order,t[-1])],'mismatch')
                    w.writerow([rep,t[1],m,order,*ts])
def check():
    from collections import defaultdict,Counter
    tr=E.truth()
    time_by=defaultdict(Counter)
    for row in csv.DictReader((R/'timings/flat.csv').read_text().splitlines()):
        time_by[row['method'],row['order'],int(row['rep'])].update({k:int(row[k])for k in row if k not in ('rep','name','method','order')})
    by=defaultdict(Counter)
    for _,name,u,raw,perm in E.inputs():
        for m in E.methods:
            pk=E.pack(raw,m)
            for order in S.ORDERS:
                work=Flat(bytes.fromhex(u),1,'flat',m)
                calls=0;traffic=76;dig=44;used=set()
                def pull(i):
                    nonlocal calls
                    calls+=1
                    return E.run(pk,m,i)
                for n,q in enumerate(S.seq(order,perm),1):
                    old=len(work.image)
                    v,_=work.step(q,pull)
                    need(v==tr[u][q],'live')
                    new=len(work.image)
                    traffic+=old+32+44
                    dig+=old
                    if q in used:traffic+=8
                    else:
                        used.add(q);traffic+=old-44+new+32;dig+=new
                    need(len(used)==calls and new==44+(60*calls+7)//8,'occupancy')
                    if n in S.C.SIZES:
                        by[m,order,n].update(bytes=new+32,traffic=traffic,digest=dig,computed=calls)
                if len(used)==32:need(work.image[44:]==W.pack([tr[u][q] for q in Q]),'word60')
    print('method,order,horizon,final_bytes,cache_traffic,cache_hash_bytes,computed,median_cpu_ns')
    for (m,order,n),a in sorted(by.items()):
        b=sorted(time_by[m,order,r]['h'+str(n)] for r in range(3))
        print(m,order,n,a['bytes'],a['traffic'],a['digest'],a['computed'],b[1],sep=',')
if __name__=='__main__':
    if sys.argv[1:]==['--clock']:run()
    else:check()
