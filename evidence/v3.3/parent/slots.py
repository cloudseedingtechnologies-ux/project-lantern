"""Follow-up to the window test. Reuse a cold block's reserved space for its expected digest."""
from pathlib import Path
from types import SimpleNamespace
from array import array
import hashlib,sys,csv,runpy,time,json,statistics
R=Path(__file__).resolve().parent
Z=SimpleNamespace(**runpy.run_path(str(R/'firefly/point.py')))
T=Z.T;V=T.A;P=T.P;need=T.need
B=32;K=P.N//B;N=2*K
class Resident:
    def __init__(self,wires,identities,roots,limit=V.LIMIT):
        self.B=B
        self.ends=array('H',[0])*N
        self.ready=bytearray((N+7)//8)
        self.wires=wires
        self.off=[0,0]
        self.reserved=V.FIXED+2*N+len(self.ready)
        total=0
        for g in range(2):
            self.off[g]=len(P.header(identities[g],B,1))+34*K
            total+=len(wires[g])-self.off[g]
        need(self.ends.itemsize==2 and N==160 and 0<=total and self.reserved+total<=limit,'capacity')
        self.reserved+=total
        self.body=bytearray(total)
        self.index=0;self.read_bytes=0;self.blocks=0;self.directory_written=0
        self.checked=0;self.ready_hits=0;self.zero_wait=0
        at=0
        for g in range(2):
            raw=wires[g];n=self.off[g]-34*K
            hdr=raw[:n]
            need(hdr==P.header(identities[g],B,1),'source')
            acc=hashlib.sha256(hdr);last=0
            for j in range(K):
                rec=raw[n+34*j:n+34*j+34]
                need(len(rec)==34,'directory')
                acc.update(rec)
                stop=P.read(rec[:2]);z=stop-last
                need(52<=z<=192 and at+z<=total,'unsupported length')
                self.body[at:at+32]=rec[2:]
                at+=z
                self.ends[g*K+j]=at
                last=stop
            need(acc.digest()==roots[g]and last+self.off[g]==len(raw),'unverified directory')
            self.index+=self.off[g]+32
        need(at==total,'layout')
        self.directory_written=34*N
    def ask(self,i):
        need(type(i)is int and 0<=i<V.N,'slot')
        j=i//B;b=1<<(j%8)
        if not(self.ready[j//8]&b):
            left=self.ends[j-1]if j else 0
            right=self.ends[j]
            g=j//K
            off=self.off[g]-(self.ends[K-1] if g else 0)
            buf=self.wires[g][off+left:off+right]
            need(len(buf)==right-left and P.H(buf)==self.body[left:left+32],'body')
            # Validate every patch before replacing the sole retained digest.
            # Validation uses at most 192 compressed and 192 unpacked logical bytes.
            need(len(P.unpack(buf,B))==6*B,'format')
            self.body[left:right]=buf
            self.ready[j//8]|=b
            self.blocks+=1
            self.read_bytes+=right-left
        else:self.ready_hits+=1
        return Z.one(self,i)
def run(clock=False):
    src=P.load()
    ref=V.reference()
    packets,_=T.stage(src,B,1)
    ids=tuple(r[0]for r in src)
    roots=tuple(bytes.fromhex(x) for x in json.loads((R/'firefly/receipt.json').read_text())['result']['sparse_32']['roots'])
    wires=tuple(w for _,w in packets)
    need(tuple(a for a,_ in packets)==roots,'pin')
    cases=T.inputs()
    result=[];samples=[]
    for rep in range(5 if clock else 1):
        for name,seq in cases.items():
            a=time.process_time_ns()
            q=Resident(wires,ids,roots)
            t=time.process_time_ns()
            out=bytearray()
            for i in seq:out.extend(q.ask(i))
            z=time.process_time_ns()
            need(out==b''.join(ref[i]for i in seq),'answer')
            # Price exact compulsory bytes independently of actual hit counts.
            seen={i//B for i in seq}
            ct=0
            for j in seen:
                g,k=divmod(j,K)
                start=len(P.header(ids[g],B,1))+34*k
                wire=wires[g]
                ct+=P.read(wire[start:start+2])-(P.read(wire[start-34:start-32])if k else 0)
            need(len(seen)==q.blocks and q.read_bytes==ct and q.ready_hits+q.blocks==len(seq),'cold')
            result.append(dict(trace=name,requests=len(seq),misses=q.blocks,hits=q.ready_hits,wait=0,
                          reserved=q.reserved,index_with_pins=q.index,payload=q.read_bytes,cold=q.index+q.read_bytes,
                          authenticated_bytes=q.index-64+q.read_bytes,hash_calls=q.blocks+2,bitset_bytes=len(q.ready),
                          initialized_bytes=len(q.body)+2*N+len(q.ready),admit_write_bytes=q.directory_written,body_writes=q.read_bytes,
                          bitset_updates=q.blocks,output_bytes=len(out),answer=P.H(out).hex()))
            samples.append(dict(rep=rep,trace=name,open_ns=t-a,serve_ns=z-t,total_ns=z-a))
    if clock:return T.csvtext(samples)
    tests=[]
    def reject(why,fn):
        try:fn()
        except ValueError as e:
            need(str(e)==why,'control '+str(e));tests.append(why);return
        raise ValueError('control passed')
    def change(buf,i):
        a=bytearray(buf);a[i]^=1;return bytes(a)
    reject('capacity',lambda:Resident(wires,ids,roots,q.reserved-1))
    reject('source',lambda:Resident(wires[::-1],ids,roots))
    reject('unverified directory',lambda:Resident((change(wires[0],q.off[0]-1),wires[1]),ids,roots))
    reject('unverified directory',lambda:Resident(wires,ids,roots[::-1]))
    reject('slot',lambda:q.ask(V.N));reject('slot',lambda:q.ask(-1))
    for j in range(N):
        g=j//K;l=q.ends[j-1]if j else 0
        pair=list(wires);pair[g]=change(wires[g],q.off[g]+l-(q.ends[K-1]if g else 0))
        f=Resident(pair,ids,roots)
        reject('body',lambda:f.ask(j*B))
        need(f.blocks==0 and not any(f.ready),'poison')
    need(len(tests)==166,'controls')
    return T.csvtext(result)
if __name__=='__main__':print(run(sys.argv[1:]==['--clock']),end='')
