"""Read the pinned physical trial, reconstruct banks and compare to the parent image."""
import gzip,hashlib,importlib.util,json,math,os,runpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'desktop/base'
TRIAL=HERE.parent/'bank_trials'
LOCKS={'early.json':'13c5ac802bf1607f76d1bc1d39115c6da7cd8c1773f3769cb534be8c68d787f1',
       'early.jsonl.gz':'532f2a8dbc8fa03b32304b3263faa6d9337cfae650a6c87ab617119b6ba904ad',
       'lock.json':'6b00c0b03f2256738332b30962466b58f6b9b999fa4337b143bc9755d67d0354',
       'draw.json':'2eadee61952be01d2292158a16e59eb1677439e53c2997384d7c65e86d9a56a9'}
def need(x,m):
    if not x: raise ValueError(m)
def sha(x):return hashlib.sha256(x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode('ascii')
def identity(x):return sha(canonical(x))
def load(p,h):
    need(not p.is_symlink() and p.is_file(),'file')
    b=p.read_bytes()
    need(sha(b)==h,p.name)
    return b
def original():
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__,'use -IBS')
    man=load(BASE/'SHA256SUMS','31835e96eb9ed44f665c82953f0bfaf1b3e7837d137623029978fdcd5166ed8d')
    pins={s[66:]:s[:64] for s in man.decode().splitlines()}
    need(len(pins)==422,'parent files')
    def source(f):
        load(BASE/f,pins[f])
        return BASE/f
    for name in ('scripts/desktop','scripts/limbs','scripts/geometry','scripts/wide','scripts/series','post/centered','independent/referee'):
        path=source(name+'.py');key=path.stem
        need(key not in sys.modules,'unloaded')
        spec=importlib.util.spec_from_file_location(key,path)
        item=importlib.util.module_from_spec(spec)
        sys.modules[key]=item
        spec.loader.exec_module(item)
    import centered,referee
    image=source('scripts/series.bin').read_bytes()
    need(image==centered.provision(),'ROM')
    trial={k:load(TRIAL/k,h)for k,h in LOCKS.items()}
    draw=json.loads(trial['draw.json']);lock=json.loads(trial['lock.json'])
    for key,h in lock['pins'].items():load(TRIAL/key,h)
    need(draw['lock']==LOCKS['lock.json'] and lock['E']==pins['challenge5/blind.py'],'draw')
    maker=runpy.run_path(str(source('challenge5/blind.py')))['cases']
    seed=bytes.fromhex(draw['hex'])
    receipt=json.loads(trial['early.json'])
    need(draw['hex']==receipt['seed'] and len(seed)==32 and receipt['generator']==lock['E'],'seed')
    raw=gzip.decompress(trial['early.jsonl.gz'])
    need(sha(raw)==receipt['records']['uncompressed_sha256'],'ledger')
    rows=[json.loads(line)for line in raw.splitlines()]
    need(len(rows)==768,'length')
    return centered,referee,image,maker,seed,receipt,rows
def units(w):
    need(type(w)is int and 0<=w<65536 and w%32768<=16256,'unit')
    e,m=divmod(w%32768,128)
    return (-1 if w>=32768 else 1)*((m+128)<<(e-1) if e else m)
def bank(rows):
    d=[[0]*65 for _ in range(7)]
    n=0
    for exponent,j,words,c in rows:
        need(-144<=exponent<=0 and 0<=j<=6 and len(words)==64 and c>0,'physical')
        n+=c
        w=c<<(144+exponent)
        d[j][0]+=w
        for i,v in enumerate(words,1):d[j][i]+=w*units(v)
    need(1<=n<=65536,'tokens')
    return tuple(map(tuple,d))
def margin(b,t,words):
    d,*v=zip(*(b if t>=0 else b[::-1]))
    # No packed Gram, no interval code. Sum squares of residual polynomials.
    out=[0]*13
    for r,w in zip(v,words,strict=True):
        z=units(w)
        e=[x-z*m for x,m in zip(r,d)]
        for i in range(7):
            for j in range(7):out[i+j]+=r[i]*r[j]-100*e[i]*e[j]
    return tuple(out)
def reconstruct(source):
    reader,ref,img,maker,seed,receipt,ledger=source
    seen=set()
    for row,(label,index,t,physical) in zip(ledger,maker(seed),strict=True):
        case=identity([t,sorted(physical)])
        need(row[:4]==[label,index,t,case] and index==len(seen) and case not in seen,'identity')
        seen.add(case)
        b=bank(physical)
        need(b==ref.make_bank(physical),'bank')
        vote=reader.decide(b,t,img)
        w,status,sig,near,lo,hi,f,bits,rule,pen,proof=vote
        q=ref.solve(b,t)
        need(tuple(q['words'])==w and ('YES' if q['feasible']else 'NO')==status,'oracle')
        need(row[5:13]==[status,status,rule,sig,near,identity(w),identity(vote),identity(q)],'record')
        need(tuple(f)==margin(b,t,w),'margin reconstruction')
        d=math.gcd(abs(t),1<<149)
        a,k=abs(t)//d,149-(d.bit_length()-1)
        route=0<abs(t)<=1<<85 and 6*a<1<<41
        need(route==(proof is not None) and reader.route(t)==((a,k)if route else None),'route')
        m=min(168,1640//(6*a).bit_length()//2*2) if route else 0
        if route:need(sum(map(abs,f))<1<<601 and reader.ORDERS[(6*a).bit_length()]==m,'order')
        yield dict(index=index,label=label,t=t,case=case,a=a,k=k,m=m,words=w,near=near,f=f,proof=proof,
                  rule=rule,status=status,policies=row[-1])
    need(len(seen)==768,'all cases')
if __name__=='__main__':
    with Path(sys.argv[1]).open('xb')as sink:
        for row in reconstruct(original()):
            sink.write(canonical(row)+b'\n')
            if not row['index']%64:print(row['index'],flush=True)
        print('PASS',flush=True)
