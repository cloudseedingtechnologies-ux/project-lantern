"""Firefly receipt replay. Run with python3 -IBS probe.py [--clock]."""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from collections import OrderedDict
from statistics import median
from time import perf_counter_ns as now
import json,runpy,sys,platform
R=Path(__file__).resolve().parent
def require(t,msg):
    if not t:raise ValueError(msg)
def H(x):return sha256(x).digest()
def u16(x):return x.to_bytes(2,'big')
def read(b):return int.from_bytes(b,'big')
SRC='87287a940d53d02da33e985da144a33ea583a391736cd77e07ab19aae0dd0020'
CODEC='1b943580746be5b2ea77f2fb3bcf5dcfa84f124aa3351c8687724922ff1854e0'
require(H((R/'codec.py').read_bytes()).hex()==CODEC,'codec')
C=SimpleNamespace(**runpy.run_path(str(R/'codec.py')))
N=2560
BLOCKS=(1,2,4,8,16,32)
CACHE=384
def load():
    path,=R.glob('213_*.json')
    raw=path.read_bytes()
    require(H(raw).hex()==SRC,'receipt pin')
    out=[]
    for name,d in sorted(json.loads(raw)['datasets'].items()):
        rows=[];cells=[]
        for k,u in sorted(d.items()):
            cells.append((k,u['seed'],u['n_shots']))
            require(k.endswith('_seed'+str(u['seed'])) and len(u['shots'])==u['n_shots'],'cell')
            for i,s in enumerate(u['shots']):
                require(type(s['id']) is int and s['id']==i,'shot')
                rows.append((s['true'],s['flags'],s['cert'],*(s[a] for a in C.ARMS)))
        require(sum(x[2] for x in cells)==len(rows)==N,'row count')
        # Strict typing and range checks in v3. Keep its exact packed layout.
        out.append(((bytes.fromhex(SRC),name,tuple(cells)),C.dense(rows,False),rows))
    require(len(out)==2,'cohorts')
    return out

# A sparse block starts with B 13-bit records, byte-aligned once at the left.
# Corrections are sorted by slot. Equal length means a 48-bit dense fallback.
UNIT=(((1<<35)-1)//127)
def sparse(plain,B):
    base=0;extra=bytearray()
    for i in range(B):
        x=read(plain[6*i:6*i+6]);base=(base<<13)|(x>>35)
        if x&((1<<35)-1)==(x>>41)*UNIT:continue
        if x&((1<<35)-1)==(x&127)*UNIT:extra.extend((i,x&127))
        else:
            extra.append(i+128)
            extra.extend(x>>k&127 for k in (28,21,14,7,0))
    p=base.to_bytes((13*B+7)//8,'big')+extra
    return p if len(p)<len(plain) else plain
def unpack(body,B):
    if len(body)==6*B:return body
    j=(13*B+7)//8
    require(j<=len(body)<6*B,'length')
    base=read(body[:j]);require(base>>(13*B)==0,'padding')
    a=[]
    for h in range(B-1,-1,-1):
        t=base>>(13*h)&8191
        a.append(t<<35|(t>>6)*UNIT)
    last=-1
    while j<len(body):
        tag=body[j];j+=1;i=tag&127
        require(last<i<B,'slot')
        last=i
        n=5 if tag>127 else 1
        p=body[j:j+n];j+=n
        require(len(p)==n and max(p)<128,'patch')
        if n==1:
            require(p[0]!=a[i]>>41,'redundant')
            patch=p[0]*UNIT
        else:
            require(len(set(p))>1,'constant')
            patch=0
            for x in p:patch=patch<<7|x
        a[i]=(a[i]>>35)<<35|patch
    return b''.join(x.to_bytes(6,'big')for x in a)
def header(meta,B,mode):
    require(B in BLOCKS and mode in (0,1),'schema')
    return b'QF31'+bytes((B,mode))+C.layout(meta)
def build(meta,plain,B,mode):
    h=header(meta,B,mode)
    directory=bytearray();payload=bytearray()
    for j in range(0,N*6,6*B):
        raw=plain[j:j+6*B]
        body=sparse(raw,B) if mode else raw
        payload+=body
        if mode:directory+=u16(len(payload))
        directory+=H(body)
    index=h+directory
    return H(index),index+payload
class Reader:
    def __init__(self,packet,meta,B,mode):
        root,wire=packet
        h=header(meta,B,mode)
        e=32+2*mode
        self.off=len(h)+e*(N//B)
        idx=wire[:self.off]
        require(len(idx)==self.off and idx.startswith(h) and H(idx)==root,'index')
        self.idx=idx;self.h=len(h);self.e=e;self.B=B;self.wire=wire
        size=read(idx[-34:-32]) if mode else N*6
        require(size==len(wire)-self.off,'size')
    def block(self,k):
        require(0<=k<N//self.B,'address')
        j=self.h+(k+1)*self.e;idx=self.idx
        if self.e==34:
            a=read(idx[j-68:j-66]) if k else 0
            b=read(idx[j-34:j-32])
            require(0<b-a<=6*self.B,'offsets')
        else:a=k*self.B*6;b=a+6*self.B
        data=self.wire[self.off+a:self.off+b]
        require(len(data)==b-a and H(data)==idx[j-32:j],'block')
        return unpack(data,self.B),b-a

def traces(src):
    rows=src[0][2]+src[1][2]
    all_ids=list(range(len(rows)))
    discord=[i for i,r in enumerate(rows) if len(set(r[3:]))>1]
    require(len(discord)==7,'archive differences')
    # Revisit the same 9-shot window three times for each review.
    local=[k for i in discord for rep in range(3) for k in range(i-4,i+5)]
    require(all(0<=i<2*N for i in local),'neighbors')
    p=sorted(all_ids,key=lambda i:H(b'QF31/probe/'+u16(i)))
    return dict(all=all_ids,random128=p[:128],shuffled=p,
                review=local,cert_unset=[i for i,r in enumerate(rows) if not r[2]])
def replay(readers,B,trace):
    cache=OrderedDict()
    slots=CACHE//(6*B)
    hits=charged=0
    answer=bytearray()
    for i in trace:
        key=i//B
        if key in cache:
            hits+=1;block=cache[key];cache.move_to_end(key)
        else:
            if len(cache)==slots:cache.popitem(last=False)
            block,cost=readers[i//N].block(i%N//B)
            cache[key]=block;charged+=cost
        j=i%B*6;answer+=block[j:j+6]
    return answer,hits,charged
def controls(src,B,mode,packets):
    meta,plain,_=src[0];r,w=packets[0];out=[]
    rd=Reader((r,w),meta,B,mode)
    def reject(label,p,k=0):
        try:Reader(p,meta,B,mode).block(k)
        except ValueError:out.append(label);return
        raise ValueError('not rejected '+label)
    reject('other cohort',packets[1])
    reject('truncated',(r,w[:-1]))
    reject('appended',(r,w+b'!'))
    bad=bytearray(w);bad[rd.h]^=1
    reject('directory',(r,bytes(bad)))
    bad=bytearray(w);bad[-1]^=1;pair=(r,bytes(bad))
    require(Reader(pair,meta,B,mode).block(0)==rd.block(0),'lazy')
    reject('last accessed block',pair,N//B-1)
    alt=plain[6:12]+plain[:6]+plain[12:]
    require(alt!=plain,'swap')
    reject('repacked slot swap',(r,build(meta,alt,B,mode)[1]))
    alt=bytearray(plain);alt[1]^=8
    reject('changed cert bit',(r,build(meta,alt,B,mode)[1]))
    rows=src[0][2].copy()
    i=next(i for i,s in enumerate(rows) if s[3]!=s[0])
    t,f,c,a,*rest=rows[i]
    rows[i]=(t,f,c,next(x for x in range(128)if x not in(t,a)),*rest)
    require(C.score(rows)==C.score(src[0][2]),'score-preserving alteration')
    reject('different wrong word same scores',(r,build(meta,C.dense(rows,False),B,mode)[1]))
    return out
def trial(src,B,mode,tr,expected,check):
    t=now()
    packets=[build(m,p,B,mode)for m,p,_ in src]
    built=now()
    readers=[Reader(pkt,q[0],B,mode)for pkt,q in zip(packets,src)]
    opened=now()
    cost=dict(build=built-t,open=opened-built)
    idx=sum(r.off for r in readers)
    pay=sum(len(w) for _,w in packets)-idx
    stats=dict(header=sum(r.h for r in readers),directory=idx-sum(r.h for r in readers),pins=64,
               payload=pay,total=64+idx+pay,roots=[r.hex()for r,_ in packets],
               hashes_build=2+2*N//B,hash_input_bytes_build=idx+pay,open_bytes_with_pins=idx+64,open_hashes=2,traces={})
    for name,seq in tr.items():
        start=now()
        answer,hits,total=replay(readers,B,seq)
        cost[name]=now()-start
        require(answer==expected[name],'wrong decision payload')
        miss=len(seq)-hits
        stats['traces'][name]=dict(hits=hits,hashes=miss,loaded_shots=miss*B,
          body_bytes=total,cold_bytes=total+idx+64)
    if check:stats['rejections']=controls(src,B,mode,packets)
    return stats,cost
def main(clock):
    start=now();src=load();prepared=now()
    tr=traces(src);plain=b''.join(p for m,p,rows in src)
    expected={k:b''.join(plain[6*i:6*i+6]for i in seq)for k,seq in tr.items()}
    setups=[(B,m)for B in BLOCKS for m in (0,1)]
    results={};timings={}
    for turn in range(5 if clock else 1):
        for B,m in setups[::1 if turn%2==0 else -1]:
            name=('sparse' if m else 'dense')+'_'+str(B)
            stats,cost=trial(src,B,m,tr,expected,not clock)
            results[name]=stats
            timings.setdefault(name,[]).append(cost)
    if clock:
        out=dict(python=platform.python_version(),repeats=5,unit='ns',common_load=prepared-start,
                 elapsed={k:{f:[t[f] for t in v] for f in v[0]}for k,v in timings.items()})
    else:
        whole=[]
        for meta,p,rows in src:
            packet=C.encode(meta,rows)[C.ENUM]
            require(C.decode(packet,meta,C.tag(meta,p,False))==rows,'v3 archive')
            whole.append(len(packet))
        for B in BLOCKS:
            # Worst payload. Every prediction differs, forcing dense fallback.
            noise=C.dense([(0,31,False,1,2,3,4,5)]*B,False)
            require(sparse(noise,B)==unpack(noise,B)==noise,'fallback')
        out=dict(source=SRC,codec=CODEC,cache_data_bytes=CACHE,cohorts=[m[1] for m,_,_ in src],
                 v3_whole_packets_before_pins=whole,
                 traces={k:dict(queries=len(seq),unique=len(set(seq)),ids_sha256=H(b''.join(map(u16,seq))).hex(),
                                answers_sha256=H(expected[k]).hex())for k,seq in tr.items()},
                 result=results)
    print(json.dumps(out,sort_keys=True,indent=1))
if __name__=='__main__':
    require(sys.argv[1:] in ([],['--clock']),'usage')
    main(bool(sys.argv[1:]))
