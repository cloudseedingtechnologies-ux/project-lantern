"""Run one signed scalar request or a private deterministic smoke test."""
from pathlib import Path
import sys,hashlib,json,argparse
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H/'strand7'),str(H/'demand6'/'oracle')]
import wire,tariff,fold,meter,bill,physical
from reader import branch,need
KNOWN={
  'zero':'0000 0000 0000 0000','wide':'0000 bf80 3f80 bf7e',
  'edit_A':'34ad 3e13 3f01 bad7','edit_B':'34ad 3e13 3f02 bad7',
  'offset_A':'8002 8001 0000 0001','offset_B':'','signs':'3f03 be08 8000 0000',
  'count_A':'0001 0000 0000 0000','count_B':''}
def sha(x):return hashlib.sha256(x).hexdigest()
def test_case(raw,q,cap,ref=False,controls=False):
    need(type(cap)is int and 0<=cap<=24576 and 1<=abs(q)<=16,'domain')
    table=fold.Session()
    report=dict(raw=sha(raw),q=q,cap=cap,readers={})
    baseline=None
    if ref:
        bounds=physical.intervals(*physical.group(raw),q)
        near,ties=physical.nearest(bounds)
        truth,ratio=physical.decision(bounds,near)
        report['offline_reference']=dict(truth=truth,nearest=physical.fmt(near),tie_count=ties,
             relative_error_minus_tenth_in_units_of_1e_minus232=None if ratio is None else [v-10**231 for v in ratio])
    for name in ('Branch102','Fold','Strand','StrandGrid'):
        pub=None
        if name=='Branch102':
            client=branch.Client(raw)
            p,s=bill.setup(raw,name)
            from struct import iter_unpack
            seal=s['credits']+len({k for k,*r in iter_unpack('<5h',raw)if k<0})
            cost=lambda n:bill.charged(p,q,name,n)
            build=lambda a:branch.Client(raw,name,a)
        elif name=='Fold':
            client=table.reader(raw)
            p,s=meter.setup(raw)
            seal=s['setup']
            cost=lambda n:meter.charged(p,q,table.public,n)
            build=lambda a:table.reader(raw,name,a)
        else:
            ss=table if name==wire.TABLE else None
            client=wire.Client(raw,name,ss)
            pub=ss.public if ss else None
            p,s=tariff.setup(raw,name)
            seal=s['setup']
            cost=lambda n:tariff.charged(p,q,name,pub,n)
            build=lambda a:wire.Client(raw,name,ss,a)
        need(p==client.packet,'seal')
        v=cost(cap)
        item=dict(result=v['outcome'],words=physical.fmt(v['words']),charge=v['credits'],setup=seal,
            startup=16616 if name in ('Fold','StrandGrid')else 1316,pages=v['pages'],public_bytes=v['rom_bytes'],
            stage=v['stage'],route=v['route'],denied=v['denied'],packet_sha256=sha(p))
        report['readers'][name]=item
        need(item['charge']<=cap,'cap')
        if v['denied']:need(not v['words']and item['result']=='HOLD','denial')
        if cap==24576:
            unmetered=client.ask(q)
            need((v['outcome'],v['words'],v['route'])==(unmetered.outcome,unmetered.words,unmetered.route),'replay')
            key=(v['box'],v['outcome'],v['words'])
            if baseline is None:baseline=key
            need(key==baseline,'signed identity')
            if ref:
                x,f,z=v['box']
                for j,(a,b) in enumerate(bounds):
                    need((x[j]-2)<<(physical.F-f)<=a<=b<=(x[j]+2)<<(physical.F-f),'interval')
                if item['result']=='YES':
                    need(physical.decision(bounds,v['words'])[0]=='YES','delivered claim')
                    item['exact_nearest_observed']=list(v['words'])==near
                if item['result']=='IMPOSSIBLE':need(truth=='IMPOSSIBLE','exclusion')
        if controls:
            need(not v['denied']and cost(v['credits'])==v,'exact allowance')
            for n in (0,v['credits']-1):
                x=cost(n)
                need(x['denied']and x['credits']<=n and x['outcome']=='HOLD'and not x['words'],'no output')
            need(build(p).packet==p,'positive binding')
            damaged=p[:2]+bytes([p[2]^1])+p[3:]
            try:build(damaged)
            except ValueError:pass
            else:raise ValueError('corrupted packet accepted')
    return report
def self_test():
    rows={}
    for name,words in KNOWN.items():
        p=H/'samples'/(name+'.bin')
        x=test_case(p.read_bytes(),1,24576,True,True)
        y=x['offline_reference']
        need(y['truth']==('YES'if words else'IMPOSSIBLE'),'label')
        for r in x['readers'].values():
            need(r['words']==words and r['result']==y['truth']and r.get('exact_nearest_observed',True),'known case')
        rows[name]=x
    for family in ('count','offset'):
        need(rows[family+'_A']['offline_reference']['nearest']==rows[family+'_B']['offline_reference']['nearest'],'opposite verdicts')
    return dict(status='PASS',cases=len(rows),full_checks=36,exact_caps=36,short_denials=72,altered_packets_rejected=36,rows=rows)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('input',type=Path,nargs='?')
    p.add_argument('q',type=int,nargs='?')
    p.add_argument('--cap',type=int,default=24576)
    p.add_argument('--reference',action='store_true')
    p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:out=self_test()
    elif a.input is not None and a.q is not None:out=test_case(a.input.read_bytes(),a.q,a.cap,a.reference)
    else:p.error('give FILE TICK or --self-test')
    print(json.dumps(out,indent=2,sort_keys=True))
