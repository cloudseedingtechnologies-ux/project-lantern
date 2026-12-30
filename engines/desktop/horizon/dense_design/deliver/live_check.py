"""Independent dimensions, full adverse control and optional replay of all former packets."""
from pathlib import Path
import sys,csv,lzma,json,argparse
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import live as m
import paired
import verify
from paired import need,sha
D=Path(__file__).resolve().parent
def verify_cost(z):
    d=z['mirror']
    n=d['columns'];a=d['abs_bands'];k=d['paired_bands'];r=d['pair_misses']
    e=d['zero_probes'];p=d['eligible'];t=d['projected_sites']
    c=d['chunks'];y=d['swap']
    need(1<=n<=257 and n-a-k in (0,1) and 0<=k<=a<=128 and r<=256*a,'support')
    need(n<=c<=n+15 and 0<=e<=160 and 0<=t<=2048*e and 0<=p<=544 and (p==0)==(e==0),'sizes')
    inv=736703+297*c+165*n+9065*a+165*k+16*r+4896*y+16906*e+t+4097*int(bool(e))+7*p
    cold=1104504+14144*n+4896*y+26632*e+p
    need(d['credits']==inv and d['historical_quartz']==cold,'invoice equation')
    need(inv<=741158+13623*n+4896*y+18954*e+4097*int(bool(e))+7*p,'worst-case')
    need(cold-inv>=363867,'gain')
    return cold-inv
def stress():
    # Factor lengths from the earlier Orbit low-precision sign challenge.
    ticks=(1,1,2,3,3,5,4,7,1,2,5,1,3,4,7,11,1,13,2,1,5,3,1,2,5,1,4,3,7,6,9,8,2)
    poly=[1]
    for i in ticks:
        poly=[x-y for x,y in zip(poly+[0]*i,[0]*i+poly)]
    out=[]
    for x,a in enumerate(poly,-128):
        n=(abs(a)+127)//128
        out.extend((x,0,a//n+int(j<a%n),0,0,0)for j in range(n))
    return out+[(-128,0,0,0,0,0)]*(2048-len(out))
def fixture(obj,sp):
    z=sp.describe(obj)
    return z['packet'],z['setup']
def fixed(sp):
    receipt=json.loads((D/'mirror-controls.json').read_bytes())
    rr={}
    # Run the same independent control runner with the new private module.
    import types
    fn=verify.compare_raw
    check=types.FunctionType(fn.__code__,dict(fn.__globals__,p=m))
    for name,rows in [*verify.generated(),('rays46',stress())]:
        raw=sp.pack(rows)
        record=check(raw,sp)
        state=m.prepare_wire(raw,sp)
        z=m.describe(state,sp)
        need(z['setup']==record['setup'],'repeat')
        record['saving']=verify_cost(z)
        record['mirror1']=z['mirror1_setup']
        if name=='rays46':
            old=paired.prepare_wire(raw,sp)
            need(fixture(old,sp)==(z['packet'],z['mirror1_setup']),'earlier negative')
            need(old.packet==state.packet,'unchanged packet')
            need(z['mirror1_setup']>record['split']>record['setup'] and z['mirror']['zero_probes']==46,'adverse')
        else:
            prev=receipt['controls'][name]
            need(z['packet']==prev['packet'] and z['mirror1_setup']==prev['setup'],'prior packet')
        rr[name]=record
    # Ensure the same reusable table handles all 160 rays, even when a
    # nonzero mask is followed by a zero and the active subset changes.
    n=0;original=sp._build.b.atlas['_witness']
    w=m.Witness(original)
    varied=list(verify.generated())
    for j,q in enumerate(sp._build.b.atlas['_RAYS']):
        r=varied[j%len(varied)][1]
        need(original(r,q)==w(r,q),'direction')
        n+=1
    need(n==160,'all rays')
    return dict(fixed=rr,all_directions=n,total_live=w.total_live,queries=sum(x['queries']for x in rr.values()),
                budget_checks=sum(x['budget_checks']for x in rr.values()))
def historical(sp,base):
    prev=json.loads((D/'mirror-history.json').read_bytes())
    pins={r['raw']:r for r in prev['streams']}
    rows=[];rates={}
    for k in ('ofresh','oext','oarc0','oarc1','oarc2'):
        d=base/k
        files=json.loads((d/'receipt.json').read_bytes())['files']
        for file in ('streams.csv','wires.xz'):
            need(sha((d/file).read_bytes())==files[file],file)
        raw=lzma.decompress((d/'wires.xz').read_bytes())
        pack=list(csv.DictReader((d/'streams.csv').open()))
        need(len(pack)*20480==len(raw),'records')
        for j,x in enumerate(pack):
            buf=raw[j*20480:(j+1)*20480]
            need(sha(buf)==x['raw'],'raw identity')
            prev=pins.pop(x['raw'])
            r=m.prepare_wire(buf,sp)
            z=m.describe(r,sp)
            need(z['packet']==x['split_sha']==prev['packet'] and x['id']==prev['id'],'old packet')
            need(z['mirror1_setup']==prev['new']and z['unpaired_setup']==prev['old'],'prior charge')
            need(z['public_reads']==prev['new_public']and z['raw_reads']==prev['new_raw'],'traffic')
            saved=verify_cost(z)
            row=dict(id=x['id'],raw=x['raw'],packet=z['packet'],old_route=x['selected'],split=prev['old'],
               mirror=prev['new'],live=z['setup'],saved=saved,probes=z['mirror']['zero_probes'],
               active=z['mirror']['projected_sites'],tariff=z['mirror']['charges'])
            for name in (prev['group'],'all','fallback'if x['selected']=='Split'else 'eligible'):
                rates.setdefault(name,Counter())
                rates[name].update({i:row[i]for i in ('split','mirror','live','saved','probes','active')})
                rates[name].update(streams=1,wins=saved>0,losses=saved<0,ties=saved==0,
                                   improved=row['live']<row['mirror'],regressed=row['live']>row['mirror'])
            rows.append(row)
            print('matched',x['id'],file=sys.stderr,flush=True)
    need(not pins and len(rows)==161,'inventory')
    return dict(rates=rates,streams=rows,smallest_saving=min(v['saved']for v in rows),
             largest_saving=max(v['saved']for v in rows),canonical_bank=sha(sp.initialize()))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--records',type=Path)
    arg=parser.parse_args()
    s=m.adapter()
    rez=historical(s,arg.records) if arg.records else fixed(s)
    print(json.dumps(rez,sort_keys=True,indent=2))
