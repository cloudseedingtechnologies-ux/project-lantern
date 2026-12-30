"""Exploratory sparse reads of fresh, fully adjudicated Lantern decision grids."""
from pathlib import Path
import sys
R0=Path(__file__).resolve().parent
sys.path[:0]=[str(R0),str(R0/'lantern')]
from service import batches,inputs,store,table,Counter,OrderedDict,H,chunks,LIMIT,D,need
import struct,csv,json
import cache32 as C,word60 as W
A=R0/'lantern'
def src():
    labels={};ordered=[]
    for t in csv.DictReader((A/'fresh/truth.csv').read_text().splitlines()):
        u=t['raw'];q=int(t['q'])
        labels[u,q]=t['verdict'],tuple(int(x,16)for x in t['words'].split())
    b=(A/'strand.bin').read_bytes()
    for t in csv.DictReader((A/'snapshots.csv').read_text().splitlines()):
        if t['order']!='draw' or t['horizon']!='32':continue
        off=2+int(t['offset']);v=b[off:off+int(t['length'])]
        need(H(v).hex()==t['sha256'] and H(v[:-32])==v[-32:],'frame')
        u=t['raw'];ordered.append((bytes.fromhex(u),v,[labels[u,q]for q in C.Q]))
    need(len(ordered)==96 and len(labels)==3072,'grids')
    return ordered
def events(s):
    def sh(tag,n):return sorted(range(n),key=lambda j:H(s+tag+j.to_bytes(2,'big')))
    p=sh(b'memo',3072)
    g=sh(b'addresses',96)
    a=[H(s+b'burst'+j.to_bytes(2,'big'))for j in range(3072)]
    z=[p[i] if a[i][0]>=192 else 32*g[(i//1536)*8+a[i][1]%8]+a[i][2]%32 for i in range(3072)]
    for name,seq in [('full',p),('warm',z),('stalled',z)]:
        times=[];t=0
        for i,j in enumerate(seq):
            if i:t+=18+a[i][3]%21+(15000 if name=='stalled' and i%29==0 else 0)
            times.append((t,j))
        yield name,times
def unpack(data,u):
    need(data[8:40]==u and data[40:44]==b'\xff'*4,'identity')
    w=data[5]
    if not w:
        need(data[:8]==b'E32F\x01\x00\x00\x01' and len(data)==284,'flat')
        v=int.from_bytes(data[44:],'little')
        return [W._read((v>>(60*j))&W.MASK)for j in range(32)]
    need(w in C.SIZES and data[:8]==b'E32C'+bytes((1,w,0,2)),'schema')
    pos=44+96//w;v=[]
    for j in range(32//w):
        a,l=struct.unpack_from('<HB',data,44+3*j)
        need(a==pos and a+l<=len(data),'offset')
        v.extend(C.decode(data[a:a+l],w));pos+=l
    need(pos==len(data)and len(v)==32,'full')
    return v
def layout(grids,sty):
    # Digest trailers relocate to the separately trusted manifest with original ID and end.
    top=bytearray();body=bytearray()
    for u,v,l in grids:
        if sty=='flat':
            a=sum(W._slot(x,y)<<(60*j)for j,(x,y)in enumerate(l))
            v=b'E32F\x01\x00\x00\x01'+u+b'\xff'*4+a.to_bytes(240,'little')
            v+=H(v)
        need(unpack(v[:-32],u)==l and H(v[:-32])==v[-32:],'binding')
        body+=v[:-32];top+=struct.pack('>H32s32s',len(body),u,v[-32:])
    need(len(top)==6336 and len(body)>LIMIT,'capacity')
    return bytes(top),bytes(body)
def run(grids,events,sty,policy,mode,top,body):
    w=int(mode[1:])if mode!='direct' else 0
    queue=0 if not w else 8*(w+1)+128
    fixed=len(top)+1024+2*96+24+queue
    cap=(LIMIT-fixed)//18;used=0
    need(cap>=chunks(284),'cells')
    cache=OrderedDict();lat=[];cold=hits=misses=evicts=peak=old=bits=cnt=busy=hold=written=0
    out=bytearray()
    for at,b in batches(events,mode):
        q={};delta=len(b)+1
        for i,(_,x) in enumerate(b):q.setdefault(x//32,[]).append((i,x%32))
        ans=bytearray(len(b)*8)
        for j in sorted(q):
            if cnt%64==0:old,bits=bits,0
            cnt+=1;reuse=(old|bits)>>j&1;bits|=1<<j
            if j in cache:
                hits+=1;cache.move_to_end(j);v=cache[j]
            else:
                end,u,dig=struct.unpack_from('>H32s32s',top,66*j)
                a=struct.unpack_from('>H',top,66*(j-1))[0]if j else 0
                v=body[a:end]
                need(u==grids[j][0]and dig==H(v) and v[8:40]==u,'wrong grid')
                delta+=3+(len(v)+63)//64;cold+=len(v);misses+=1
                if policy=='always' or reuse:
                    while chunks(len(v))+used>cap:
                        k,prev=cache.popitem(last=False);used-=chunks(len(prev));evicts+=1
                    cache[j]=v;used+=chunks(len(v));peak=max(used,peak);written+=len(v)
            data=unpack(v,v[8:40])
            for i,t in q[j]:
                pair=data[t];need(pair==grids[j][2][t],'decision/word')
                hold+=pair[0]=='HOLD'
                ans[8*i:8*i+8]=W._slot(*pair).to_bytes(8,'little')
        out+=ans
        busy=max(at,busy)+delta;lat.extend(busy-t for t,x in b)
    need(peak<=cap and len(out)==len(events)*8 and not hold,'outputs')
    return dict(trace='',style=sty,policy=policy,window=mode,archive=len(body)+len(top),manifest=len(top),
        body=len(body),requests=len(events),probes=cnt,loads=misses,hits=hits,evicts=evicts,reads=cold+len(top),
        writes=written,output=len(out),capacity=LIMIT,reserved=fixed+cap*18,max_cells=peak,queue=queue,
        late=sum(x>D for x in lat),p99=sorted(lat)[(99*len(lat)-1)//100],worst=max(lat),digest=H(out).hex())
def main():
    s=inputs();g=src();rows=[];seen={}
    for sty in ('flat','adaptive'):
        top,body=layout(g,sty)
        for name,seq in events(s):
            for pol in ['always','selective']:
                for mode in ('direct','w64','t16','t64','t256'):
                    d=run(g,seq,sty,pol,mode,top,body);d['trace']=name
                    need(seen.setdefault(name,d['digest'])==d['digest'],'join')
                    rows.append(d)
    store('combined.csv',table(rows))
    print('PASS combined',len(rows),sum(r['requests']for r in rows))
if __name__=='__main__':main()
