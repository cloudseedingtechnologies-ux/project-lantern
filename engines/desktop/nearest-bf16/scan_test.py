"""Compare full-information scan implementations with the submitted results.
python3 -IBS scan_test.py BASE [--bench NEW_TIMING.json | --measurements FILE]
"""
from pathlib import Path
from time import process_time_ns as tick
import os,sys,json,hashlib,gzip,statistics,itertools
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import scan,panel
from run import sha,need,put,rows
METHODS=('direct','ordinary','weighted')
def prepare(root):
    global L,F
    L,F=scan.init(root)
    poly=L.coeffs(root/'sources')
    return poly

def cases(root,fresh=False):
    if fresh:
        raw=gzip.decompress((HERE/'fresh/calls.jsonl.gz').read_bytes())
        need(sha(raw)=='9ff2b0f9b4750caee825571cf13f5089da92dc8952ef657d0eba18f6a7c84745','fresh')
        for (k,rs,qs),entry in zip(panel.inputs(L),map(json.loads,raw.splitlines()),strict=True):
            need(list(k)==entry['stream'],'stream')
            yield k,rs,qs,[[r['key'],r['old_hex'],r['original'],r['hex']] for r in entry['outputs']]
    else:
        # 'first' also contains both orders of earlier extensions.
        data=[r for r in rows(root/'integration/run/decisions.jsonl.gz') if r['panel']=='first'
              and r['key'][0] in ('initial','plain','two_cell')]
        items={tuple(r['key']):r for r in data}
        need(len(data)==len(items),'duplicate input')
        corrected={tuple(r['key']):r['hex'] for r in json.loads((HERE/'trial02/records.json').read_bytes())['attempts']}
        need(len(items)==1728 and len(corrected)==50,'material')
        for k,rs,qs in L.blocks('main'):
            expected=[]
            for key,u,d in qs:
                r=items.pop(key)
                z=r['old_hex'] if r['original']=='PASS' else corrected.pop(key)
                expected.append([list(key),r['old_hex'],r['original'],z])
            yield k,rs,qs,expected
        need(not items and not corrected,'unused truth')
def unit(k,rs,qs,expected,m,tables,reverse=False):
    a=tick();st,packet=scan.setup(rs,m,tables);b=tick()
    got=list(st.ask(qs))
    out=L.canonical(got);digest=sha(out);c=tick()
    need(out==L.canonical(expected),'decision or word mismatch '+str((k,m)))
    size=None
    if packet:
        size=len(packet[0])+len(packet[1])
        if reverse:need(list(rs)==scan.decode(*packet,restore=True),'reconstruction')
    return (dict(prepare=b-a,answer=c-b,total=c-a),dict(head=k,method=m,packet_bytes=size,sha256=digest,
            packet_sha256=packet[1].hex() if packet else None,pairs=st.p,rows=len(rs),cases=len(expected)))
def controls(tables):
    doc=L.parse(HERE/'example/input.json');rs,qs=L.inputs(doc)
    packet,pin=scan.encode(rs)
    need(packet[:4]==b'MW33','paired')
    negative={}
    def invalid(item,fn):
        try:fn()
        except ValueError as e:negative[item]=str(e)
        else:raise ValueError('should reject '+item)
    def decode(b):return scan.decode(b,hashlib.sha256(b).digest())
    invalid('wrong pin',lambda:scan.decode(packet,b'x'*32))
    invalid('short',lambda:decode(packet[:-1]))
    invalid('extra',lambda:decode(packet+b'\0'))
    invalid('unknown format',lambda:decode(b'else'+packet[4:]))
    invalid('repeated ordinal',lambda:decode(packet[:15]+packet[8:15]+packet[22:]))
    invalid('correction',lambda:decode(packet[:8+7*128]+b'\x81'+packet[9+7*128:]))
    invalid('value',lambda:decode(packet[:-41]+b'\xff'*41))
    a,b,v,m=rs[0]
    invalid('mass',lambda:scan.encode([(a,b,v,1024),(a,b,v,1)]))
    invalid('bool',lambda:scan.encode([(a,b,v,True)]))
    zeros=(0,)*64
    z=[(a,b,zeros,1)]
    one,raw=scan.setup(z,'weighted',tables)
    need(raw[0][:4]==b'LF33' and one.p==0 and scan.decode(*raw,restore=True)==z,'ordinary fallback')
    need(all(y[2:] == ['HOLD',None] for y in one.ask(qs)),'unproven zero')
    # Nonunit masses and all 129 symbols. A massive partner must carry the correction.
    for code in range(129):
        vv=[0]*64
        if code:vv[(code-1)%64]=1 if code<=64 else -1
        z=[(a,b,zeros,2),(a,b,tuple(vv),1022)]
        compressed,p=scan.setup(z,'weighted',tables)
        need(compressed.p==1 and scan.decode(*p,restore=True)==z,'mass pair')
        direct,_=scan.setup(z,'direct',tables)
        need(list(compressed.ask(qs))==list(direct.ask(qs)),'paired truth')
        H=compressed.total([7*w+1 for w in compressed.m])
        need(H[1]==[1022*(7*1022+1)*x for x in vv],'weighted numerator')
    return dict(rejected=negative,weighted_symbols=129,unresolved_zero='HOLD',odd_fallback='LF33')
def report(root,poly):
    tables=F.Tables(poly)
    result={'controls':controls(tables)}
    for group in ('main','fresh'):
        storage=Counter();counts=Counter();records=[]
        for k,rs,qs,expected in cases(root,group=='fresh'):
            counts.update(r[2] if r[3] else 'WITHHELD' for r in expected)
            for m in METHODS:
                _,s=unit(k,rs,qs,expected,m,tables,True)
                if s['packet_bytes']:storage[m]+=s['packet_bytes']
                records.append(s)
        result[group]=dict(records=records,packets=storage,physical_calls=counts,
            restored=sum(q['packet_bytes'] is not None for q in records),
            unequal_groups=sum(len(set(z[3] for z in rs))>1 for k,rs,qs,expected in cases(root,group=='fresh')))
    return result
def summarize(d):
    logs=d['timings'];need(len(logs)==432 and len(d['tables'])==6,'coverage')
    summary={}
    for m in METHODS:
        runs=[]
        for turn in range(6):
            parts=[r for r in logs if r['turn']==turn and r['method']==m]
            need(len(parts)==24,'sample')
            begin=d['tables'][turn]
            runs.append(dict(setup=begin+sum(r['prepare'] for r in parts),
                             answer=sum(r['answer'] for r in parts),total=begin+sum(r['total'] for r in parts)))
        summary[m]=dict(runs=runs,medians={k:int(statistics.median(r[k] for r in runs)) for k in runs[0]})
    return summary
def benchmark(root,poly,dest,cold):
    sets=list(cases(root,True))[::2]
    tables=F.Tables(poly)
    entry={'tables':[],'timings':[],'clock':'process_time_ns','python':sys.version.split()[0],'warmup':[]}
    for m in METHODS:entry['warmup'].append(dict(method=m,**unit(*sets[0],m,tables)[0]))
    order=list(itertools.permutations(METHODS))
    for turn in range(6):
        if cold:
            F.d.expgrid.cache_clear()
            F.d.tangent.cache_clear()
        t=tick();tables=F.Tables(poly);entry['tables'].append(tick()-t)
        for j,case in enumerate(sets):
            for stage,m in enumerate(order[(turn+j)%6]):
                ts,s=unit(*case,m,tables)
                entry['timings'].append(dict(turn=turn,stage=stage,**s,**ts))
    entry['summary']=summarize(entry)
    if cold:entry['grid']='cold'
    print(put(dest,entry))
def check_timing(d):
    earlier=json.loads((HERE/'scan_results.json').read_bytes())
    records=[z for z in earlier['fresh']['records'] if z['head'][0]=='original']
    byname={(q['head'][1],q['method']):q for q in records}
    need(len(byname)==72 and summarize(d)==d['summary'],'timed sample')
    order=list(itertools.permutations(METHODS))
    for j,r in enumerate(d['timings']):
        turn,slot=divmod(j,72);stream,stage=divmod(slot,3)
        m=order[(turn+stream)%6][stage]
        need((turn,stage,m)==(r['turn'],r['stage'],r['method']) and
             r['total']==r['prepare']+r['answer'] and min(r['answer'],r['prepare'])>0,'rotation')
        need(all(r[k]==v for k,v in byname[7131800+stream,m].items()),'timing input')
    print('432 full-information timing records checked')
if __name__=='__main__':
    os.umask(0o077)
    root=Path(sys.argv[1]).resolve()
    if len(sys.argv)==2:print(json.dumps(report(root,prepare(root)),sort_keys=True,indent=2))
    elif sys.argv[2] in ('--bench','--cold'):benchmark(root,prepare(root),Path(sys.argv[3]),sys.argv[2]=='--cold')
    elif sys.argv[2]=='--measurements':check_timing(json.loads(Path(sys.argv[3]).read_bytes()))
    else:raise SystemExit(__doc__)
