"""EE3 external check | Desktop Demand v1.0.0. No original candidate execution."""
from pathlib import Path
import io,sys,json,hashlib,runpy,lzma,csv,collections
R=Path(__file__).resolve().parent
def need(v,why):
    if not v:raise ValueError(why)
def h(b):return hashlib.sha256(b).hexdigest()
def pin(name,digest):
    b=(R/name).read_bytes()
    need(h(b)==digest,name);return b
def run():
    index=pin('Demand.index','d8aa4ca62ce482336a178c977672f4cbe8544604aa58027d4e3ae68c1714cd22')
    for l in index.decode().splitlines():
        d,f=l.split('  ',1)
        if f in ('records/new/raw.xz','records/new/streams.json','records/scoreB/ledger.csv'):pin(Path(f).name,d)
    freeze=json.loads(pin('lantern/freeze.json','f2ec69884531168402cbbcd5ce1889cd457a865e3ba3be8d087aab247911aef7'))
    for file,p in freeze['source'].items():
        if file!='lantern/fresh.py':pin(file,p)
    orig=pin('results/packets.csv','08bf4fa057bb313946e1485f7ab097c7b343ec68a585c6f5fa63fb58ab487361')
    known={r['raw']for r in csv.DictReader(orig.decode().splitlines())};need(len(known)==368,'prior')
    W,O,S=[runpy.run_path(str(R/p))for p in ('lantern/wire.py','oracle/oracle.py','lantern/second.py')]
    meta=json.loads((R/'streams.json').read_bytes());b=lzma.decompress((R/'raw.xz').read_bytes())
    need(len(meta)==64 and len(b)==64*20480,'panel')
    methods=['EagerReuse','Line102','Branch102','Safe102','Swift']
    ledger={}
    with (R/'ledger.csv').open()as f:
        for t in csv.DictReader(f):
            key=t['raw'],int(t['q']),t['method']
            need(key not in ledger,'duplicate');ledger[key]=t
    need(len(ledger)==10240,'ledger')
    f=collections.defaultdict(collections.Counter);stats=collections.Counter()
    packets=bytearray()
    for j,r in enumerate(meta):
        raw=b[20480*j:20480*(j+1)];u=h(raw)
        need(r['raw']==u and u not in known and tuple(sorted(r['queries']))==W['Q'],'source')
        known.add(u)
        rows=[];g=S['groups'](raw)
        for q in W['Q']:
            o=O['decide'](raw,q)
            v=o['verdict'];w=tuple(int(x,16)for x in o['words'].split())
            need(v in ('YES','IMPOSSIBLE') and S['check'](g,q,(v,w))==v,'enclosure')
            rows.append((v,w))
        a=W['candidates'](rows,u)
        for packet in a.values():W['admit'](packet,u,rows)
        p=a['adaptive'];packets+=p
        dec=W['read'](p,u)
        group=f[r['family']]
        for obj in (group,stats):
            obj.update({k:len(x)for k,x in a.items()});obj['streams']+=1
            obj['smaller_than_dense_zlib9']+=int(len(p)<len(a['dense_zlib9']))
            obj['larger_than_dense_zlib9']+=int(len(p)>len(a['dense_zlib9']))
        for q,(v,w)in zip(W['Q'],dec):
            group[v]+=1;stats[v]+=1
            out=W['answer'](dec,q)[1]
            wordstr=' '.join('%04x'%i for i in w)
            for m in methods:
                t=ledger.pop((u,q,m))
                need(t['name']==r['name']and t['family']==r['family']and r['queries'][int(t['position'])-1]==q,'address')
                need(t['truth']==t['result']==v and t['nearest']==wordstr,'decision')
                ans='' if out is None else wordstr
                if m=='Swift':
                    stats['swift_signed_zero_differences']+=int(ans!=t['words'])
                    ans=' '.join('0000'if i=='8000'else i for i in ans.split())
                need(t['words']==ans,'policy word')
                stats['archived_statuses']+=1;stats['archived_delivered_words']+=4*int(out is not None)
    need(not ledger and len(known)==432,'coverage')
    return dict(stats=stats,groups=f,sha256=h(packets),common_streams=0,methods=methods),packets
if __name__=='__main__':
    summary,b=run();p=R/'demand.bin'
    if sys.argv[1:]==['--create']:
        with p.open('xb')as f:f.write(b)
    need(p.read_bytes()==b,'byte mismatch')
    print(json.dumps(summary,indent=2,sort_keys=True))
