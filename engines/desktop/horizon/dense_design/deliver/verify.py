"""Independent readback of the packet, physical controls and raw identity."""
from pathlib import Path
import argparse,csv,sys,json,lzma
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paired as p
from paired import need,sha
import startup
def ledger(m,sp):
    x=p.describe(m,sp)
    need(x['setup']==sum(x['mirror']['charges'].values())+x['extension'],'component sum')
    need(x['setup']==sp._build.cost(x['mirror']['units'])+x['extension'],'tariff')
    need(x['pins']['public']==p.PUBLIC_SHA and len(m.packet)==15872,'state')
    return x
def compare_raw(raw,sp):
    # Check before and after the legacy extension, including inactive padding.
    oldrows=sp.unpack(raw)
    oldbase,orig=sp._build.b.build(oldrows,sp._build.b.make())
    newbase,meta,rows=p.base(raw,sp)
    need(newbase==oldbase and rows==oldrows,'all 544 Quartz cells')
    need(meta['historical_quartz']==orig['credits'] and meta['historical_rom']==orig['rom_bytes']and
         meta['historical_raw']==orig['logical_raw_bytes'],'old model')
    new=p.prepare_wire(raw,sp)
    old=sp.prepare_wire(raw)
    x=ledger(new,sp)
    v=sp.describe(old)
    need(new.packet==old.packet and new.rom==old.rom,'packet')
    for k in old.meta:
        if k not in ('estimate','original'):need(new.meta[k]==old.meta[k],k)
    for k,j in (('setup','setup'),('raw_reads','raw'),('public_reads','public')):
        need(x['unpaired_'+j]==v[k],k)
    n=0
    for a,b in ((-16,0),(0,-16),(15,-1),(-3,0),(0,16),(3,9),(-3,-9),(1,1),(-7,4)):
        out=sp.ask(old,a,b)
        need(sp.ask(new,a,b)==out,'meter')
        need(out['decision']in ('YES','IMPOSSIBLE','HOLD'),'label')
        if out['decision']!='HOLD':
            for cap in (out['credits'],out['credits']-1,0):
                t=sp.ask(new,a,b,cap)
                need(t==sp.ask(old,a,b,cap),'denial parity')
                if cap<out['credits']:need(t['decision']=='HOLD'and t['words']==[],'partial delivery')
                else:need(t==out,'exact debit')
                n+=1
    return dict(raw=sha(raw),pre_extension=sha(oldbase),packet=sha(old.packet),setup=x['setup'],
                split=v['setup'],public=x['public_reads'],old_public=v['public_reads'],queries=9,
                budget_checks=n,mirror=x['mirror'],extension=x['extension'])
def generated():
    yield 'positive_extreme',[(128,0,128,128,128,128)]*2048
    yield 'negative_extreme',[(-128,0,-128,-128,-128,-128)]*2048
    yield 'signed_zero',[(j%247-121,j%113-55,k,-k,0,0)for j in range(1024)for k in (127,-127)]
    yield 'two_sides',[(x%257-128,(-1 if x%5 else 1)*(x%127+1),
            (x*103)%257-128,128,-128,(x*17)%257-128)for x in range(2048)]
    yield 'asymmetric',[(-128,128,128,-128,15,0)]*1537+[
            (x%257-128,x%251-125,x%249-124,(x*77)%257-128,-128,128)for x in range(511)]
    yield 'singletons',[(x%27+4,x%29-32,128,-128,(3*x)%257-128,0)for x in range(2048)]
    yield 'chunk_edge',[(x,y,x,-y,128,-128)for x in range(-64,64)for y in range(-8,8)]
    yield 'full',[(x%257-128,(x*25+x//257)%257-128,(33*x)%257-128,
                (41*x)%257-128,(17*x)%257-128,(7*x)%257-128)for x in range(2048)]
def controls(sp):
    rom=sp.initialize()
    get=p.pair_read(rom,sp._build.b)
    ref=sp._build.b.lookup(rom)
    values=sp._build.b.TICKS
    for t in values:
        u,v=get(t)
        need((u,v)==(ref(t),ref(-t)) and max(u+v,abs(u-v))<1<<240,'paired floors')
    r=startup.make(sp)
    need((r['sha256'],r['start'])==(p.PUBLIC_SHA,p.STARTUP),'bounded construction')
    need(r==json.loads(Path(__file__).with_name('startup.json').read_bytes()),'startup receipt')
    wb=[ref(2048)]*257
    slots=[(i%257,256|(256<<255),256|(256<<255))for i in range(2048)]
    for n in (1,127,128,129,255,256,257,1537,2048):
        m=wb[0]*n
        need(p.band(slots[:n],wb)==(m,128*m,128*m,128*m,128*m),'carry')
    n=0
    for raw in (b'',bytes(20479),bytes(20481),bytes(20479)+b'\x01',b'\x01\x01'+bytes(20478),
              bytes(6)+b'@'+bytes(20473),bytearray(20480)):
        try:p.prepare_wire(raw,sp)
        except ValueError:n+=1
        else:raise AssertionError('malformed raw')
    cases={k:compare_raw(sp.pack(rows),sp)for k,rows in generated()}
    return dict(controls=cases,sites=1913,chunk_edges=9,malformed=n,canonical_bank=sha(rom),
                setup_sum=sum(r['setup']for r in cases.values()),baseline_sum=sum(r['split']for r in cases.values()),
                query_checks=sum(r['queries']for r in cases.values()),budget_checks=sum(r['budget_checks']for r in cases.values()))
def historical(sp,base):
    seen=set();rates={};rows=[]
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
            need(sha(buf)==x['raw']and x['raw']not in seen,'raw identity')
            seen.add(x['raw'])
            r=p.prepare_wire(buf,sp)
            z=ledger(r,sp)
            need(z['packet']==x['split_sha'],'old packet')
            for a,b in [('setup','seal'),('raw','raw'),('public','public')]:
                need(z['unpaired_'+a]==int(x['split_'+b]),'old charge')
            marked=x['selected']=='Split'
            tag='fresh'if k=='ofresh'else'extension'if k=='oext'else'prior'
            row=dict(group=tag,id=x['id'],raw=x['raw'],sites=int(x['j']),packet=z['packet'],old_route=x['selected'],
                     old=z['unpaired_setup'],new=z['setup'],saved=z['unpaired_setup']-z['setup'],
                     old_raw=z['unpaired_raw'],new_raw=z['raw_reads'],old_public=z['unpaired_public'],
                     new_public=z['public_reads'],unchanged_extension=z['extension'],probes=z['mirror']['zero_probes'],
                     columns=z['mirror']['columns'],paired=z['mirror']['paired_bands'],swap=z['mirror']['swap'])
            for name in (tag,'all','fallback'if marked else 'eligible'):
                rates.setdefault(name,Counter())
                rates[name].update({i:row[i]for i in ('old','new','saved','old_raw','new_raw','old_public','new_public','unchanged_extension')})
                rates[name].update(streams=1,wins=row['saved']>0,losses=row['saved']<0,ties=row['saved']==0)
            rows.append(row)
            print('matched',x['id'],file=sys.stderr,flush=True)
    need(len(seen)==161,'scope')
    return dict(rates=rates,streams=rows,canonical_bank=sha(sp.initialize()))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--records',type=Path)
    a=parser.parse_args()
    sp=p.adapter()
    result=historical(sp,a.records)if a.records else controls(sp)
    print(json.dumps(result,sort_keys=True,indent=2))
