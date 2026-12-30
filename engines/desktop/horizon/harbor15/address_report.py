"""Post-draw cross-tabulation of all 384 Breakwater addresses. No selection or repair."""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib,sys,json,lzma,csv
def need(x,m):
    if not x:raise ValueError(m)
def dig(x):return hashlib.sha256(x).hexdigest()
def first(d):
    obj=json.loads((d/'receipt.json').read_bytes())
    need({f.name:dig(f.read_bytes()) for f in d.iterdir() if f.name!='receipt.json'}==obj['files'],'receipt')
    return list(map(json.loads,(d/'streams.jsonl').read_text().splitlines()))
def report(folder):
    items=['f','ha','td','z','q','rv']
    source={u:folder/(u+'breakwater') for u in items}
    meta={u:first(d)for u,d in source.items()}
    loops={u:iter(map(json.loads,lzma.decompress((d/('ledger.jsonl.xz' if u=='f' else 'calls.jsonl.xz')).read_bytes()).splitlines())) for u,d in source.items()}
    raw=iter(lzma.decompress((source['f']/'wires.xz').read_bytes()))
    seen=set();out=[]
    for info in zip(*(meta[u] for u in items),strict=True):
        h=info[0]
        w=bytes(next(raw) for i in range(20480))
        need(all(m['raw']==dig(w) and m['id']==h['id'] for m in info),'wire')
        for i in range(1,h['planner']['horizon']+1):
            rows=[next(loops[u])for u in items]
            f,ha,td,z,q,rv=rows
            key=h['raw'],*f['q']
            need(key not in seen and all((e['id'],e['q'],e.get('index',e.get('i')))==(h['id'],f['q'],i) for e in rows),'address')
            seen.add(key)
            row=dict(id=h['id'],family=h['family'],wire=h['raw'],index=i,a=f['q'][0],b=f['q'][1],truth=f['truth'],nearest=f['nearest'])
            data={'harbor':ha['Shore'],'harbor64':ha['Ripple'],'horner':z['Horner'],'tide':td['Shore'],'tide64':td['Ripple'],'shore':q['Shore'],'ripple':rv['Ripple']}
            for name,x in data.items():
                need(x['y']in('HOLD','YES'if f['truth']=='POSSIBLE'else'IMPOSSIBLE'),'accuracy')
                need((x['y']=='YES')==bool(x['w']),'delivery')
                if x['cert']:need(x['w']==f['nearest'] and not x['risk'],'unproved word')
                for k in ('y','w','cert','risk','mismatch','v'):
                    row[name+'_'+k]=x[k]
                if name in ('harbor','harbor64'):row[name+'_plan']='/'.join(map(str,x['plan']))
            out.append(row)
    need(next(raw,None)is None and all(next(e,None)is None for e in loops.values())and len(seen)==384,'count')
    writer=csv.DictWriter(sys.stdout,fieldnames=list(out[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(out)
if __name__=='__main__':report(Path(sys.argv[1]))
