"""Mosaic decision archive. A hash of evidence identifies it, never replaces a proof."""
from hashlib import sha256
import json, re, statistics, struct, time, zlib

FIELDS=set('wire packet a b y words risk proof v reads visits policy'.split())
STATES=('HOLD','YES','IMPOSSIBLE')
HEAD=struct.Struct('>4sBI')
ROW=struct.Struct('>32s32sbbB8sHIB32s')
SHORT=struct.Struct('>bbBHIB')
HEX=re.compile('[0-9a-f]{64}')
WORDS=re.compile('[0-9a-f]{4}( [0-9a-f]{4}){3}')
METHODS=('jsonl','fixed','jsonl_deflate','fixed_deflate','columns','mosaic')
MAX=128*1024*1024
def require(ok):
    if not ok: raise ValueError('decision archive mismatch')

def validate(rows):
    require(type(rows) is list and 0<len(rows)<=1000000)
    require(type(rows[0]) is dict and 'policy' in rows[0])
    label=rows[0]['policy']
    require(type(label) is str and 1<=len(label.encode())<=65535)
    packets={}
    for r in rows:
        require(type(r) is dict and r.keys()==FIELDS)
        require(type(r['policy']) is str and r['policy']==label)
        require(all(type(r[k]) is str and HEX.fullmatch(r[k]) for k in ('packet','wire','proof')))
        require(packets.setdefault(r['wire'],r['packet'])==r['packet'])
        require(all(type(r[k]) is int for k in ('a','b','risk','v','reads','visits')))
        require(1<=abs(r['a'])+abs(r['b'])<=16 and 0<=r['v']<=24576)
        require(0<=r['reads']<2**32 and 0<=r['visits']<=15 and 0<=r['risk']<=15)
        require(type(r['y']) is str and r['y'] in STATES and type(r['words']) is str)
        if r['y']=='YES':
            require(WORDS.fullmatch(r['words']) and all(int(x,16)&0x7f80!=0x7f80 for x in r['words'].split()))
        else: require(r['words']=='')
    return packets

def lines(rows):
    return b''.join((json.dumps(r,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode() for r in rows)

def _bind(rows):
    return sha256(b'Mosaic/decisions/1\0'+lines(rows)).digest()

def commit(rows):
    """Obtain at origin or from an independently rederived list. Supply separately."""
    validate(rows)
    return _bind(rows)

def words(r):
    return bytes.fromhex(r['words'])
def fields(r):
    return r['a'],r['b'],STATES.index(r['y'])*16+r['risk']
def charges(r):
    return r['v'],r['reads'],r['visits']
def make(w,p,a,b,t,z,v,rd,h,f,label):
    require(t<48)
    if t//16!=1: require(not any(z))
    return dict(wire=w.hex(),packet=p.hex(),a=a,b=b,y=STATES[t//16],risk=t%16,
                words=z.hex(' ',2) if t//16==1 else '',v=v,reads=rd,visits=h,
                proof=f.hex(),policy=label)

def _frame(kind,n,payload):
    require(len(payload)<=MAX)
    raw=HEAD.pack(b'MDC1',kind,n)+payload
    return raw+sha256(raw).digest()

def _width(d): return 1 if d<=256 else 2 if d<=65536 else 4

def _pack(kind,rows,pairs):
    n=len(rows)
    if kind in (0,2):
        body=lines(rows)
    else:
        label=rows[0]['policy'].encode()
        body=struct.pack('>H',len(label))+label
        if kind in (1,3):
            body+=b''.join(ROW.pack(bytes.fromhex(r['wire']),bytes.fromhex(r['packet']),*fields(r),
                                words(r),*charges(r),bytes.fromhex(r['proof'])) for r in rows)
        else:
            ix={w:i for i,w in enumerate(pairs)}
            size=_width(len(ix))
            body+=struct.pack('>I',len(ix))+b''.join(bytes.fromhex(w+p) for w,p in pairs.items())
            indices=b''.join(ix[r['wire']].to_bytes(size,'big') for r in rows)
            short=b''.join(SHORT.pack(*fields(r),*charges(r)) for r in rows)
            meta=indices+b''.join(short[j::SHORT.size] for j in range(SHORT.size))+b''.join(words(r) for r in rows)
            if kind==5:meta=zlib.compress(meta,9)
            body+=meta+b''.join(bytes.fromhex(r['proof']) for r in rows)
    require(len(body)<=MAX)
    if kind in (2,3):body=zlib.compress(body,9)
    return _frame(kind,n,body)

def encode(rows):return _pack(5,rows,validate(rows))

def _expand(source,limit):
    obj=zlib.decompressobj()
    out=obj.decompress(source,limit+1)
    require(obj.eof and len(out)<=limit and not obj.unused_data and not obj.unconsumed_tail)
    return out

def _unpack(blob,expected,requested):
    require(type(expected) is bytes and len(expected)==32)
    require(type(blob) is bytes and 41<=len(blob)<=MAX+41 and sha256(blob[:-32]).digest()==blob[-32:])
    magic,k,n=HEAD.unpack_from(blob)
    require(magic==b'MDC1' and k==requested and 0<n<=1000000)
    body=blob[9:-32]
    if k in (2,3):body=_expand(body,MAX)
    if k in (0,2):
        rows=[json.loads(x) for x in body.splitlines()]
        require(len(rows)==n and lines(rows)==body)
    else:
        m=struct.unpack_from('>H',body)[0]
        label=body[2:m+2].decode()
        body=body[m+2:]
        if k in (1,3):
            require(len(body)==ROW.size*n)
            rows=[make(*parts,label) for parts in ROW.iter_unpack(body)]
        else:
            d=struct.unpack_from('>I',body)[0]
            size=_width(d)
            start=4+d*64
            require(1<=d<=n and len(body)>=start+32*n)
            pairs=list(struct.iter_unpack('>32s32s',body[4:start]))
            coeff=body[start:-32*n]
            if k==5:coeff=_expand(coeff,n*(size+SHORT.size+8))
            split=n*(size+SHORT.size)
            require(split<=len(coeff)<=split+8*n)
            short=bytearray(n*SHORT.size)
            for j in range(SHORT.size):short[j::SHORT.size]=coeff[(size+j)*n:(size+j+1)*n]
            rows=[]
            seen={}
            for i,(a,b,t,v,rd,h) in enumerate(SHORT.iter_unpack(short)):
                ind=int.from_bytes(coeff[size*i:size*(i+1)],'big')
                require(ind<d)
                w,p=pairs[ind]
                require(seen.setdefault(w,len(seen))==ind)
                z=coeff[split:split+8] if t//16==1 else b''
                split+=len(z)
                j=len(body)-32*n+32*i
                rows.append(make(w,p,a,b,t,z,v,rd,h,body[j:j+32],label))
            require(split==len(coeff) and len(seen)==d)
    validate(rows)
    require(_bind(rows)==expected)
    return rows

def decode(blob,expected):
    try:return _unpack(blob,expected,5)
    except (IndexError,struct.error,UnicodeError,zlib.error) as e:raise ValueError('invalid decision archive') from e

def controls():
    a=dict(wire='a'*64,packet='b'*64,proof='c'*64,policy='toy',y='YES',risk=0,
           a=16,b=0,words='8000 0000 0004 0004',v=24576,visits=15,reads=2**32-1)
    b=dict(a,y='IMPOSSIBLE',a=-1,b=-1,words='',risk=15)
    c=dict(a,y='HOLD',words='',visits=0,reads=0,v=0)
    rows=[a,b,c,a]
    ok=commit(rows)
    blob=encode(rows);require(decode(blob,ok)==rows)
    checked=[]
    def reject(label,f):
        try:f()
        except ValueError:checked.append(label);return
        raise ArithmeticError(label)
    for key,val in dict(proof='d'*64,policy='renamed',packet='e'*64,wire='f'*64).items():
        reject(key,lambda:decode(encode([dict(x,**{key:val}) for x in rows]),ok))
    for key,val in (('words','0000 0000 0004 0004'),('risk',1),('a',-16),('visits',14),('reads',3),('v',24575)):
        reject(key,lambda:decode(encode([dict(a,**{key:val}),b,c,a]),ok))
    reject('order',lambda:decode(encode([b,a,c,a]),ok))
    reject('decision',lambda:decode(encode([a,dict(b,y='HOLD'),c,a]),ok))
    reject('missing',lambda:decode(encode(rows[:-1]),ok))
    reject('truncated',lambda:decode(blob[:-1],ok))
    reject('append',lambda:decode(blob+b' ',ok))
    reject('missing pin',lambda:decode(blob,None))
    for k,v in [('v',24577),('visits',16),('reads',2**32),('a',True),('words','7f80 0000 0000 0000'),('risk',16)]:
        reject('malformed '+k,lambda:encode([dict(a,**{k:v})]))
    return checked

def run(rows):
    pin=commit(rows)
    jars=[_pack(k,rows,validate(rows)) for k in range(len(METHODS))]
    require(decode(jars[-1],pin)==rows)
    times={name:{'encode':[],'verify_decode':[]} for name in METHODS}
    bind=[]
    for rnd in range(len(METHODS)):
        start=time.perf_counter_ns();p=commit(rows);bind.append(time.perf_counter_ns()-start)
        require(p==pin)
        for j in range(len(METHODS)):
            k=(j+rnd)%len(METHODS)
            entry=times[METHODS[k]]
            start=time.perf_counter_ns();blob=_pack(k,rows,validate(rows));mid=time.perf_counter_ns()
            out=_unpack(blob,pin,k);stop=time.perf_counter_ns()
            entry['encode'].append(mid-start);entry['verify_decode'].append(stop-mid)
            require(blob==jars[k] and out==rows)
    med={name:{k:statistics.median(v) for k,v in a.items()} for name,a in times.items()}
    sizes={name:len(blob)+32 for name,blob in zip(METHODS,jars)}
    n=len(rows);d=len(validate(rows));y=sum(r['y']=='YES' for r in rows)
    ledger=dict(frame=41,expected=32,policy=2+len(rows[0]['policy'].encode()),dictionary=4+64*d,
                proofs=32*n)
    ledger['compressed_meta']=sizes['mosaic']-sum(ledger.values())
    raw=n*(_width(d)+SHORT.size)+8*y
    require(raw-ledger['compressed_meta']==sizes['columns']-sizes['mosaic'])
    return jars[-1],dict(rows=n,streams=d,yes=y,expected=pin.hex(),sizes=sizes,ledger=ledger,
        uncompressed_meta=raw,archive_sha256=sha256(jars[-1]).hexdigest(),controls=controls(),
        zlib=zlib.ZLIB_RUNTIME_VERSION,timing=dict(samples_ns=times,median_ns=med,commit_ns=bind,commit_median_ns=statistics.median(bind)))
if __name__=='__main__': print(json.dumps(controls()))
