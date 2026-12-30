"""Reproduce Split and sign ledger for 125 historical streams and bind the locked Orbit credit traces."""
import csv,json,lzma,hashlib,sys
from pathlib import Path
def sha(buf):return hashlib.sha256(buf).hexdigest()
def need(a,k):
    if not a:raise ValueError(k)
def pinned(path,h):
    b=path.read_bytes()
    need(not path.is_symlink() and sha(b)==h,path)
    return b
PINS={
    'delivery9/negative_zero.py':'4ad4d60007551ae6616a356be58c44520df76aea5d5137598e644feac4191897',
    'orbit9/reader.py':'d26b8558ce10ef06139096a0beaa7187fcea29dd87be033a73bcdad4980232ad',
    'orbit9/kernel.py':'a6cff9d578b3199633eaab100ff3277eb418cbc8ad8c87964b9ac7205f8a2f15',
    'orbit9/powers.py':'583a538544a4c398390b1688d90f9a05a9b6db4e6bf8c061b7cc93b479fdc8f5',
    'orbit9/switch.py':'b968f9c2b79de9469cdc138d9383ba11d4e1a52559fe4cd248919c6bbcc554f3',
    'demand6/charge_gate.py':'adb77d169b8234faecee1ed91d7c33cdc39b6101ce92c46ae1cda0c985b40b66',
    'orbit_split/deliver/SHA256SUMS':'7e5a413408761a114795d11ec549f9ff032fd2c3c76e82fee5bbd1203b2b7bbb'
}
PINS_R=['3ab87e6dfd959bb2273d6d482d66d6605ff75a3d72399746c6a8eb47beab8d71',
        'd911c42c6040999915cc5c20dc3a0cce5f4af12a42462ec55e0dc52b99e9c47c',
        'da0d2745574f735c4d9ccc44fb3086d360d19dfc4f750b9403bddc099123f0ab']
def parse(s):return tuple(int(x,16) for x in s.split())
def normalized(t):return tuple(0 if i==32768 else i for i in t)
def take(method,final,displayed):
    need(method['outcome']==('YES' if final else 'IMPOSSIBLE'),method)
    need(method['truth']==('POSSIBLE' if final else 'IMPOSSIBLE'),method)
    k=parse(method['nearest'])
    numeric=bool(final) and normalized(final)!=normalized(k)
    sign=bool(final) and not numeric and final!=k
    if displayed:
        need(numeric==int(method['nonnearest']) and sign==int(method['zero_sign']),method)
    return (1 if numeric else 2 if sign else 0)
def features(rows):
    groups={(x,y) for x,y,*_ in rows}
    n=len(groups)
    sx={r[0] for r in groups};sy={r[1]for r in groups};m=min(len(sx),len(sy))
    p=min(n,1+16*max(max(sx)-min(sx),max(sy)-min(sy)))
    return n,m,p
def collect(root):
    for f,h in PINS.items():pinned(root/f,h)
    spbase=root/'orbit_split/deliver'
    for line in (spbase/'SHA256SUMS').read_text().splitlines():
        h,f=line.split('  ')
        need((spbase/f).resolve().is_relative_to(spbase.resolve()),f)
        pinned(spbase/f,h)
    sys.path.insert(0,str(root/'delivery9'))
    from negative_zero import sp,read
    data={}
    r=root/('records' if (root/'records/oarc0').is_dir() else 'work')
    for i,archive in enumerate(PINS_R):
        base=r/f'oarc{i}'
        f=json.loads(pinned(base/'receipt.json',archive))['files']
        for name in ('streams.csv','decisions.csv.xz','wires.xz'):pinned(base/name,f[name])
        with lzma.open(base/'wires.xz')as wire,(base/'streams.csv').open()as ds,lzma.open(base/'decisions.csv.xz','rt')as fd:
            trace=csv.DictReader(fd)
            for d in csv.DictReader(ds):
                uid=d['id'];raw=wire.read(20480)
                need(d['raw']==sha(raw) and uid not in data,uid)
                state=sp.prepare_wire(raw);m=sp.describe(state)
                for t,k in [('setup','split_seal'),('raw_reads','split_raw'),('public_reads','split_public')]:
                    need(m[t]==int(d[k]),uid)
                need(m['packet']==d['split_sha'],uid)
                j,z,p=features(sp.unpack(raw));h=int(d['queries'])
                eligible=j<=558 and 11*j+49*p+1706<=24576
                need(j==int(d['j']) and p==int(d['Pbound']) and int(d['screen'])==57972 and
                     d['selected']==('Orbit' if eligible else 'Split'),uid)
                qs=set();rows=[]
                for ordinal in range(1,h+1):
                    temp=[next(trace)for _ in range(7)]
                    v={m['method']:m for m in temp}
                    need(len(v)==7,uid)
                    b,o=v['Split'],v['Orbit']
                    q=(int(b['a']),int(b['b']))
                    need(q not in qs and 1<=abs(q[0])+abs(q[1])<=16,q);qs.add(q)
                    for mth in temp:
                        need(mth['id']==uid and int(mth['ordinal'])==ordinal and all(mth[x]==b[x] for x in ('a','b','truth','nearest')),uid)
                    t=read(state,*q)
                    need(t['decision']==b['outcome'] and not t['denied'] and t['original']==parse(b['delivered'])
                         and m['packet']==b['packet'] and int(b['credits'])+t['extra']==t['credits']<=24576
                         and (t['visits'],t['public'])==(int(b['visits']),int(b['public'])),q)
                    need(normalized(t['original'])==normalized(t['words']),q)
                    sb=take(b,t['original'],True);ss=take(b,t['words'],False)
                    need(t['original']==t['words']or (sb==2 and ss==0),q)
                    core=[*q,int(t['decision']=='YES'),int(b['credits']),int(b['visits'])*512+int(b['public']),sb,t['extra'],ss]
                    if eligible:
                        need(o['packet']==d['orbit_sha'] and not o['stopped'] and int(o['credits'])<=24576,uid)
                        core.extend((int(o['credits']),int(o['visits'])*512+int(o['public']),take(o,parse(o['delivered']),True)))
                    rows.append(core)
                data[uid]=dict(raw=d['raw'],J=j,M=z,P=p,H=h,seal=m['setup'],reads=m['raw_reads']+m['public_reads'],eligible=eligible,calls=rows)
                print('checked',uid,file=sys.stderr,flush=True)
            need(next(trace,None)is None and not wire.read(1),'complete')
    need(len(data)==125 and len({d['raw']for d in data.values()})==125 and sum(d['H'] for d in data.values())==61499,'scope')
    return data
if __name__=='__main__':
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__,'use python3 -IBS')
    data=collect(Path(sys.argv[1]).resolve())
    buf=(json.dumps(data,separators=(',',':'),sort_keys=True)+'\n').encode()
    print(sha(buf),file=sys.stderr)
    sys.stdout.buffer.write(lzma.compress(buf,preset=2))
