"""Offline cost audit. Use from an initialized Port32 + Refill scratch copy.
Run with python3 -IBS near/refill_price/audit.py <Apex/streams.xz> <Higher/streams.xz>.
The optional input streams are held separately from the constructed controls.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from math import comb
from bisect import bisect_right
from itertools import accumulate
import sys, json, lzma, struct

ROOT=Path(__file__).resolve().parents[2]
N=ROOT/'near'
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(N/'refill'),str(N/'price_audit')]
from bounds import caps,cold,increment,fee,check,PRICE,CAP,tail_extra
def sha(b):return sha256(b).hexdigest()

PINS={
    'near/refill/refill.py':'538b87864bfa744ce25587c4b2ad6409c50c9917f7d154f1e7a93c98d0f41ac6',
    'near/refill/SPEC.md':'8fce5a796ed3c92da00cb60d032fae3147dcb478af09908ff9bf873f4c208249',
    'near/trim_s/slim.py':'b2b1ce99dbccbe6b47b8a8568adc75056ae2d467704eb6917308a5a16c6e2f82',
    'near/trim/trim.py':'f90e83afbf7114dfa86b8ff17dc8d00b74e23f9f68b368522e4152ff4ac24033',
    'near/paired/port.py':'26735b70ba2b5502b17bb78b1a7a60528dca14a6a40b002dd0c4c0277b8478a6',
    'halo/arithmetic.py':'378d31ca476b9977621dfb178adc5dcefda8eae55bdc00ffc2149abbafe3eb37',
    'input/old/meter.py':'4551aaff3d4667e1cd2ee20c8a8ff7d193887dca8c29e80fce2e0ab286a54c8a',
    'input/old/regulated.py':'91a5a5e99567a132d797925e4a2a1ae46c41ae7fd37b8a0733a62fae43b9f22c'}
for k,v in PINS.items():check(sha((ROOT/k).read_bytes())==v,k)
import refill as r
from recount import gate,prep
from physical import Truth
old=r.meter.Meter
check(r.meter.PRICE==PRICE,'tariff')
check(sha(Path(r.meter.__file__).read_bytes())==PINS['input/old/meter.py'],'loaded meter')
WORDS=struct.Struct('<5h')
Q=tuple(q for q in range(-16,17) if q)
TABLE=r.rom()
check(len(TABLE)==69649 and tuple(r.TICKS)==Q,'tables')
for j in range(1,17):
    a=65280+(j-1)*83
    check(int.from_bytes(TABLE[a:a+83],'little')==increment(j),'cold ROM')

def controls():
    """Attain the length bound with canceling but nonzero marked coordinates."""
    # (x-1)^12 (x^2-1) has small integer coefficients on positions 0..14.
    c=[(-1)**i*comb(12,i) for i in range(13)]
    v=[a-b for a,b in zip([0,0]+c,c+[0,0])]
    for mask in range(16):
        body=bytearray()
        for i in range(257):
            n=16 if i<85 else 4
            x=v[i] if i<len(v) else 0
            A,R=divmod(x,n)
            for h in range(n):
                val=A+int(h<R)
                row=[0 if mask>>k&1 else (-val if k&1 else val) for k in range(4)]
                check(max(map(abs,row))<=128,'control')
                body+=WORDS.pack(i-128,*row)
        yield 'line'+str(mask),bytes(body)
    yield 'largest',WORDS.pack(-128,-128,127,128,0)*2048
    yield 'counts',b''.join(WORDS.pack(i,128,-128,1,0)*n for i,n in enumerate([254,255,256,1283]))

def archived(paths):
    if not paths:return
    check(len(paths)==2,'two optional paths required')
    for p,label,pin in zip(paths,['apex','higher'],[
        '58b25c5c5b4244e6ae926b2c61e5451e77129390627ac060336a953f669b0563',
        '03403e54da911fe0949aeb01b9363a635c6ad2e0a141ee5b92cf8c4e0c748ad9']):
        b=Path(p).read_bytes()
        check(sha(b)==pin,'archived raw pin')
        data=lzma.decompress(b)
        check(len(data)==40960,'two streams')
        for j in range(2):
            raw=data[j*20480:(j+1)*20480]
            yield label+str(j),raw
            yield label+str(j)+'mirror',b''.join(WORDS.pack(-k,*cols)for k,*cols in WORDS.iter_unpack(raw))

def rows(raw):
    check(len(raw)==20480,'stream')
    b=[[0]*5 for _ in range(257)]
    for k,*v in WORDS.iter_unpack(raw):
        check(max(map(abs,[k,*v]))<=128,'range')
        for i,x in enumerate([1,*v]):b[k+128][i]+=x
    return [tuple(x) if x[0] else None for x in b]

class Seen:
    """Record every requested range, including duplicate slices."""
    def __init__(self,data):
        self.data=data
        self.touched=[]
    def __len__(self):return len(self.data)
    def __getitem__(self,key):
        check(type(key)==slice and key.step is None,'range access')
        self.touched.append((key.start or 0,key.stop))
        return self.data[key]

class MeterProbe(old):
    def tick(self,key):
        super().tick(key)
        self.keys.append(key)
    def op(self,token,*args):
        before=self.cost
        v=super().op(token,*args)
        bits=list(map(int.bit_length,args))
        broad=max(bits)>511 or token=='Mult' and sum(bits)>511
        c=PRICE.get(token,1)+int(broad)*2
        check(len(args)<=2 and self.cost-before==c,'instruction')
        if token=='Mult':
            check(max(bits)<=511,'operand width')
            self.stats['mul']=max(self.stats['mul'],max(bits))
            self.stats['product']=max(self.stats['product'],v.bit_length())
        self.stats['result']=max(self.stats['result'],v.bit_length())
        check(self.stats['result']<=1023,'result width')
        return v

def inspect(data,q,event):
    t,rom=Seen(data),Seen(TABLE)
    MeterProbe.stats=Counter()
    MeterProbe.keys=[]
    r.meter.Meter=MeterProbe
    try:
        seen=r.read(t,rom,q)
    finally:
        r.meter.Meter=old
    check(seen==event and Counter(MeterProbe.keys)==Counter(event['units']),'meter replay')
    refill=event['trace'][-1]['action']=='refill'
    i=65280+(abs(q)-1)*83
    check(t.touched==([(0,512),(512,2560)] if refill else [(0,512)]),'mechanical tree traffic')
    check(rom.touched==([(i,i+83)] if refill else []),'mechanical ROM traffic')
    check(not event['opens'] and event['visits']==([1,2,3,4,5] if refill else [1]),'declared traffic')
    check(event['table_bytes']==(83 if refill else 0),'reported ROM bytes')
    return MeterProbe.stats, MeterProbe.keys

def actual_counts(data,bins,q,event,truth):
    """Closed counts on all branches, separate from tick observation."""
    marks=int.from_bytes(data[3:7],'little')
    marked=bool(marks>>Q.index(q)&1)
    trace=event['trace']
    mask=data[2]&15
    a=4-mask.bit_count()
    g=data[2]>>4
    check(event['attempts']==len(trace) and 1<=len(trace)<=4 and not event['denied'],'schedule')
    if marked:
        count=Counter(Compare=1,Mult=1,Sub=1,min=1)
        if g:count.update(LShift=1,RShift=1,Sub=1,Compare=a,BitAnd=a)
        initial=8*data[1]-(6 if data[1]>=14 else 5)
    else:
        check(len(trace)==1 and trace[0]['fraction']==3,'ordinary')
        count,_=prep('Port32',data,q,(trace[0]['centers'],3,trace[0]['radius'],mask))
    vote='HOLD'
    for j,x in enumerate(trace):
        centers=tuple(x['centers'])
        check(mask==x['mask'] and vote=='HOLD','dispatch')
        if x['action']=='refill':
            check(marked and j==len(trace)-1 and 0<j<=3,'retry sequence')
            exact,charges=cold(bins,q,mask)
            check(x['fraction']==498 and x['radius']==2 and centers==exact,'cold ratio')
            count+=charges
        elif marked:
            check(j<=2,'first attempt count')
            if x['fraction']!=initial:count.update(Add=1,Mult=1)
        box=centers,x['fraction'],x['radius'],mask
        truth.normalized(x)
        words,vote,yes,no=gate(box)
        check(list(x['words'])==words and x['ok']==(vote=='YES'),'proposal')
        count+=yes
        check(x['cost']==fee(count),'positive')
        if no:
            count+=no
            check(x['negative']['cost']==fee(count) and x['negative']['impossible']==(vote=='IMPOSSIBLE'),'negative')
    check(event['outcome']==vote and tuple(event['words'])==(tuple(words)if vote=='YES'else()),'delivery')
    check(fee(count)==event['credits'] and count==Counter(event['units']),'independent tariff')
    check(fee(count)<= (19581 if marked else 303),'universal cap')
    check(vote=='HOLD' or (vote=='YES')==truth.feasible,'verdict')
    if vote=='YES':check(truth.passes(words),'delivery accuracy')
    return count

def cutoffs(data,q,event,sequence):
    costs=list(accumulate(PRICE[k] for k in sequence))
    check(costs[-1]==event['credits'] and r.read(data,TABLE,q,costs[-1])==event,'exact cap')
    targets={0,1,costs[-1]-1}
    if 'rom' in sequence:
        j=sequence.index('rom')
        targets.update([costs[j-1],costs[j]-1,costs[j],costs[j]+1])
        targets.update([event['trace'][-2]['negative']['cost']+u for u in (-1,0,1)])
        targets.update([costs[sequence.index('wide',j)],costs[sequence.index('FloorDiv',j)]])
    denials=Counter()
    for amount in sorted(targets):
        z=r.read(data,TABLE,q,amount)
        p=bisect_right(costs,amount)
        check(z['outcome']==z['status']=='HOLD' and not z['words'] and z['denied']==sequence[p],'short')
        check(Counter(z['units'])==Counter(sequence[:p]) and z['credits']==(costs[p-1]if p else 0),'prefix')
        check(z['table_bytes']==(83 if 'rom' in sequence[:p]else 0),'partial ROM')
        denials[z['denied']]+=1
    return denials

def prefix_only(data,bins,q,mask):
    """Direct branch exercise. No vote or acceptance credit."""
    m=old(CAP,TABLE)
    decoded=r.unpack(data[512:2560],m.op)
    check(decoded==bins,'packed bins')
    p=m.op('abs',q)
    if m.op('Lt',q,0):decoded.reverse()
    m.tick('rom')
    calculated=r.arithmetic(decoded,increment(p),mask,m.op)
    exact,charges=cold(bins,q,mask)
    check(calculated==exact and charges==Counter(m.t),'direct retry prefix')
    return fee(charges)

def run(paths):
    summary=caps()
    denials=Counter()
    peaks=Counter()
    visits=Counter()
    retry=[]
    records=[]
    pref=[]
    for name,raw in [*controls(),*archived(paths)]:
        bins=rows(raw)
        groups={i-128:r0 for i,r0 in enumerate(bins)if r0}
        data=r.build(raw,TABLE)
        mask=data[2]&15
        n=data[0]&63
        flags=int.from_bytes(data[3:7],'little')
        tail=(257+sum(tail_extra(x[0])for x in bins if x))if n else 0
        check(tail<=1884 and not any(data[512+tail:]),'tail padding')
        if name.startswith('line') and name!='line15':
            check(tail==1884 and mask==int(name[4:]),'attained length')
            for q in [-1,1]:
                check(flags>>Q.index(q)&1,'expected occupied mark')
                pref.append(dict(name=name,q=q,credits=prefix_only(data,bins,q,mask)))
        totals=Counter()
        for q in Q:
            result=r.read(data,TABLE,q)
            stats,sequence=inspect(data,q,result)
            truth=Truth(groups,q)
            count=actual_counts(data,bins,q,result,truth)
            denials+=cutoffs(data,q,result,sequence)
            for k,v in stats.items():peaks[k]=max(peaks[k],v)
            peaks['attempts']=max(peaks['attempts'],result['attempts'])
            peaks['credits']=max(peaks['credits'],result['credits'])
            visits[len(result['visits'])]+=1
            totals[result['outcome']]+=1
            totals['credits']+=fee(count)
            if result['table_bytes']:
                retry.append(dict(name=name,q=q,mask=mask,vote=result['outcome'],words=result['words'],
                    total=fee(count),units=count,parent=result['trace'][-2]['negative']['cost']))
        records.append(dict(name=name,sha256=sha(raw),packed=sha(data),n=n,tail=tail,counts=totals))
    check(len(pref)==30,'controls')
    if paths:check(len(retry)==8,'expected four contacts and four reflections')
    return dict(status='PASS',bounds=summary,pins=PINS,rom=sha(TABLE),peaks=peaks,
                delivered_by_stream=records,retries=retry,partial_denials=denials,visits=visits,
                cold_prefix_only=pref)

if __name__=='__main__':
    check(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'use -IBS')
    print(json.dumps(run(sys.argv[1:]),sort_keys=True,indent=2))
