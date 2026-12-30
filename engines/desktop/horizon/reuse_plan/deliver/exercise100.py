"""Run the prospectively usable dispatch kernel on locked historical inputs, and check each chosen packet."""
from pathlib import Path
import csv,json,sys,lzma
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from collect import pinned,PINS,PINS_R,need,sha
from selector import admit,prefix,prepare,early,PROBE,PROBE_FEE,FEE,RAW,HIST,BANK,GUARD,counted
def study(root,B=65536):
    for f,h in PINS.items():pinned(root/f,h)
    sys.path.insert(0,str(root/'orbit9'))
    import switch as sw
    z=json.loads(lzma.decompress(pinned(HERE/'events.json.xz','30d1d90cccf10da622c7ff925a48de0e49bcc79c8919d1bfe47394433d30da6b')))
    base=root/('records'if(root/'records/oarc0').is_dir()else 'work')
    traces={}
    for i,h in enumerate(PINS_R):
        p=base/f'oarc{i}'
        m=json.loads(pinned(p/'receipt.json',h))['files']
        for name in ('streams.csv','wires.xz'):pinned(p/name,m[name])
        with lzma.open(p/'wires.xz')as wire,(p/'streams.csv').open()as book:
            for r in csv.DictReader(book):
                k=r['id'];d=z[k];raw=wire.read(RAW);H=d['H'];j=d['J'];n=d['M'];P=d['P']
                need(sha(raw)==d['raw']==r['raw'] and k not in traces,k)
                u,v=prefix(raw[:PROBE*7]);x=sw.reader.unpack(raw)
                need((u,v)==(len({r[:2]for r in x[:PROBE]}),min(len({r[i]for r in x[:PROBE]})for i in (0,1))),k)
                need(j-n>=u-v and j>=u and n>=v,'monotonicity')
                need(counted(x)==(n,sw.reader.combine(x)),'counted')
                for h0 in range(1,545):
                    need(not early(u,v,h0)or not admit(j,n,P,h0),'witness')
                runs={}
                for opt in (False,True):
                    method,s,seal,reads=prepare(raw,H,sw.reader,sw.split,opt,B)
                    enabled=opt and H>=512
                    stop=enabled and early(u,v,H,B)
                    extra=GUARD*opt+PROBE_FEE*enabled+(FEE+HIST)*(not stop)
                    input_bytes=6*512*enabled+RAW*(not stop)
                    yes=admit(j,n,P,H,B)
                    need((method=='Orbit')==yes,'selection')
                    need(seal==extra+(BANK if yes else d['seal']),'seal')
                    need(reads==input_bytes+(0 if yes else d['reads']),'reads')
                    need(sha(s.packet)==r['orbit_sha'if yes else 'split_sha'],'packet')
                    runs['prefix'if opt else 'simple']=[method,seal,reads,sha(s.packet),stop]
                    del s
                traces[k]=dict(prefix=[u,v],paths=runs)
        print('checked part',i,file=sys.stderr,flush=True)
    need(set(z)==set(traces),'complete')
    return traces
if __name__=='__main__':
    print(json.dumps(study(Path(sys.argv[1]).resolve(),54400),sort_keys=True,separators=(',',':')))
