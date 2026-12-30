"""Retrospective kit validation, outside timing. Paths are explicit."""
from pathlib import Path
import hashlib,json,csv,io,lzma,struct,sys

def need(ok,*why):
    if not ok:raise ValueError(why)
def sha(data):return hashlib.sha256(data).hexdigest()
HERE=Path(__file__).resolve().parent
PARENT=dict(mix='Mix',ctrl='Controls',trial='Trial',grid='Grid',**{x:x for x in 'Witness Low Marked Again Higher Apex'.split()})
OTHER='Four All Seal SealGrid Relay RelayGrid Side Fixed'.split()

def totals(rows):
    fields='old credits saved constant_saved same_saved flag_reads first_checks walk_saved walk_hits walks marks scans'.split()
    return dict(streams=len(rows),sums={f:sum(r[f]for r in rows)for f in fields},
                active=sum(r['mask']!=15 for r in rows),improved=sum(r['saved']>0 for r in rows),
                equal=sum(r['saved']==0 for r in rows),regressed=sum(r['saved']<0 for r in rows),
                peak=max(r['credits']for r in rows))
def qualify(parent,new,kit,prior,emit=False):
    need(__debug__,'requires assertions')
    sys.path[:0]=[str(HERE),str(kit)]
    for name,h in {
        'side.py':'e183bba07c43f2d4f77d5772ef467af1ed7061bee14585cddb988d490d5e6e54',
        'relay.py':'376c2195e68a3d88798bf30710f8e9f1384f06eae822020b2554241078a69947',
        'compact.py':'cf9b39d7ec2a4af9d8dd0d9cc0088d628529357e48a848dba5113e8fdebdb2b9',
        'zero102.py':'5875c78cca81c966c282a0da4e1512ea8d4cdbba05bc5822024b5a12762ef9af',
        'kernels.py':'2bab34ec52ecfaec16ac4d91555c79a8218bf5321d76f627d7185593b4783e6a',
        'arithmetic.py':'378d31ca476b9977621dfb178adc5dcefda8eae55bdc00ffc2149abbafe3eb37'
    }.items():need(sha((kit/name).read_bytes())==h,'kit',name)
    import eager,eager_meter,zero102
    need(sha(prior.read_bytes())=='37717592e6d4c365d38b532ac3bb20c12acfb7b35ec4323834349327232349ae','base')
    with prior.open(newline='')as a:
        old={(q['tag'],q['panel'],q['name'],q['raw']):q for q in csv.DictReader(a)}
    records=[]
    positives={}
    seen=set()
    for t in [*PARENT,*OTHER]:
        src=parent/('ad'+PARENT[t])if t in PARENT else new/('ad'+t)
        packets=new/('w'+t)/'packets.xz'
        items=json.loads((src/'streams.json').read_bytes())
        local=[]
        with lzma.open(src/'streams.xz')as raw_in,lzma.open(packets)as pkt_in:
            for s in items:
                raw=raw_in.read(20480)
                pkt=pkt_in.read(15872)
                need(len(raw)==20480 and len(pkt)==15872 and sha(raw)==s['raw'],'source')
                key=t,s['panel'],s['name'],s['raw']
                need(key not in seen and key in old,'identity')
                seen.add(key)
                a=old[key]
                by=eager.seal(raw)
                need(by==pkt==zero102.SignedReceiver(raw).packet,'packet',key)
                v=eager_meter.measure(raw)
                need(v['mask']==int(a['mask'])and v['marks']==int(a['marked_addresses']),'layout')
                need(v['walks']+v['walk_hits']==int(a['side_walks'])+int(a['sign_walks']),'walks')
                need(v['walk_hits']==int(a['double_walks']),'duplicates')
                need(v['same_saved']<=int(a['side_same']),'equality probes')
                delta=v['constant_saved']+v['same_saved']+v['walk_saved']-2*v['flag_reads']
                need(v['credits']==int(a['zero'])-delta,'charge',key,v,a)
                item=dict(tag=t,panel=s['panel'],name=s['name'],raw=s['raw'],packet=sha(pkt),
                          old=int(a['zero']),saved=delta,**v)
                local.append(item)
            need(not raw_in.read(1)and not pkt_in.read(1),'trailing bytes')
        positives[t]=totals(local)
        records.extend(local)
    need(seen==set(old),'inventory')
    distinct={r['raw']:r for r in records if r['tag']!='Fixed'}
    out=io.StringIO(newline='')
    w=csv.DictWriter(out,fieldnames=list(records[0]),lineterminator='\n')
    w.writeheader();w.writerows(records)
    data=out.getvalue().encode()
    if emit:
        with (HERE/'retrospective.csv').open('xb')as f:f.write(data)
    need(data==(HERE/'retrospective.csv').read_bytes(),'CSV')
    # Both positive and negative flags must survive repeated reads on their own stream.
    # These are arithmetic branch tests on synthetic group sums only.
    flags=[-1]*4
    g=[[0]*5 for _ in range(257)]
    g[77]=[2,2,-1,0,0]
    g[243]=[4,4,-1,0,0]
    need(eager._constant(g,0,1<<127,1,flags),'constant')
    need(not eager._constant(g,1,1<<126,-1,flags),'nonconstant')
    need(flags==[True,False,-1,-1],'cache')
    for i in range(3):
        need(eager._constant(g,0,1<<127,1,flags),'true hit')
        need(not eager._constant(g,1,(1<<126)-i,-1,flags),'false hit')
    zeros=bytes(20480)
    need(eager.charge(zeros)==31761 and eager.seal(zeros)==zero102.SignedReceiver(zeros).packet,'exact zero')
    for f in [eager.charge,eager.seal]:
        for b in [bytearray(zeros),zeros[1:],zeros+b'x',struct.pack('<h',129)+zeros[2:],zeros[:-2]+struct.pack('<h',-129)]:
            try:f(b)
            except ValueError:continue
            raise ValueError('invalid stream accepted')
    summary=dict(status='PASS',csv=sha(data),panels=positives,main_unique=totals(list(distinct.values())),
                 all_occurrences=totals(records),invalid_rejections=10,addresses=32*len(records),
                 initialization=eager.INIT_CREDITS,public_bytes=eager.PUBLIC_BYTES,
                 sources={f:sha((HERE/f).read_bytes())for f in ('eager.py','eager_meter.py')})
    print(json.dumps(summary,sort_keys=True,indent=2))
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('parent_records','factor_records','kit_folder','setup_csv'):p.add_argument(name,type=Path)
    p.add_argument('--initial-csv',action='store_true')
    args=p.parse_args()
    qualify(args.parent_records,args.factor_records,args.kit_folder,args.setup_csv,args.initial_csv)
