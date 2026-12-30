"""Replay the Strand panel as data. Never import Desktop Strand programs."""
from pathlib import Path
import csv,hashlib,sys,lzma,json,collections,runpy
R=Path(__file__).resolve().parent
PARENT='a8a65a50f6218c44c8cc340d0570718f1503cdba703e80bd17e9c2da3a4ecdfb'
PINS={
    'raw.xz':'09ace1e9210a7c1a3ba2f2e34a8127531dacc0cc64eb6c15abe66f2285acdfa2',
    'streams.json':'3ca589b1dc39276d857fd8fea11da06231d8ae282b09a17ee26382af42683210',
    'receipt.json':'022904b90f85f1624830acde260e67753bf54617e75ee679592fa4d842f05e11',
    'ledger.csv.xz':'279425af6deb347a874bc3d2bf58bdab4b36018cf5fdd2a9d1edefac6c5efb8e',
    '../ref/oracle.py':'41ff501aad680150dd0424213a3f44cc613ee00bf3266c017f80d5b0ae624c3d',
    '../ref/second.py':'7e1e1aa955b55c65f41705cc1040b4c4e88cb089574d022100b3efead5ec405e',
    '../cache31.py':'5600ac58902445e15e48360f80e94c365b2509b32212854b96afc4ca3a289ae1',
    '../word60.py':'e6831b4d9a3256631300ccc3edfcabe705cd57e819748ec2d8f7970b58f7d035'}
def need(v,msg):
    if not v:raise ValueError(msg)
def h(x):return hashlib.sha256(x).hexdigest()
def pinned(f):
    x=(R/f).read_bytes()
    need(h(x)==PINS[f],f)
    return x
def run():
    for f in PINS:pinned(f)
    sys.path.insert(0,str(R.parent))
    import cache31 as c
    O,S=[runpy.run_path(str(R.parent/'ref'/f)) for f in ('oracle.py','second.py')]
    blob=lzma.decompress(pinned('raw.xz'))
    meta=json.loads(pinned('streams.json'))
    receipt=json.loads(pinned('receipt.json'))
    ledger=lzma.decompress(pinned('ledger.csv.xz'))
    need(h(ledger)==receipt['files']['ledger.csv'],'ledger hash')
    need(len(meta)==48 and len(blob)==48*20480,'physical size')
    archived={}
    for t in csv.DictReader(ledger.decode().splitlines()):
        if t['method']!='Strand':continue
        key=(t['raw'],int(t['q']))
        need(key not in archived,'duplicate')
        archived[key]=t
    need(len(archived)==1536,'coverage')
    stats=collections.Counter()
    family=collections.defaultdict(collections.Counter)
    cost=collections.defaultdict(collections.Counter)
    roots=hashlib.sha256()
    names=set()
    for i,s in enumerate(meta):
        b=blob[20480*i:20480*(i+1)]
        u=h(b)
        order=s['queries']
        need(u==s['raw'] and s['name'] not in names and tuple(sorted(order))==c.Q,'raw or permutation')
        names.add(s['name'])
        g=S['groups'](b)
        ref={}
        for pos,q in enumerate(order,1):
            a=O['decide'](b,q)
            v=a['verdict']
            words=tuple(int(t,16)for t in a['words'].split())
            need(v in ('YES','IMPOSSIBLE') and S['check'](g,q,(v,words))==v,'dual reader')
            ref[q]=(v,words)
            r=archived.pop((u,q))
            need(all(r[k]==s[k]for k in ('scope','family','name')) and int(r['position'])==pos,'join')
            need(r['truth']==v==r['result']and r['nearest']==a['words'],'verdict and recorded nearest')
            need(r['words']==(a['words'] if v=='YES' else ''),'delivered words')
            for d in (stats,family[s['family']]):
                d[v]+=1
                d['nearest_words']+=4
                d['delivered_words']+=4*int(v=='YES')
                d['nearest_neg_zero']+=words.count(32768)
                d['delivered_neg_zero']+=words.count(32768)*int(v=='YES')
                d['bits_%d'%a['bits']]+=1
        # The stock codec has two method slots. Reserve slot zero within a separate
        # domain for replaying already adjudicated records, never a Branch execution.
        identity=c.H(b'EE31/Strand/offline/v1/'+bytes.fromhex(PARENT)+bytes.fromhex(u))
        for size in c.SIZES:
            body=None
            for policy in ('lazy','fill'):
                z=c.Cache(identity,size,policy,'Branch102')
                kept={}
                def ask(q):
                    need(q not in kept,'repeated compute')
                    kept[q]=ref[q]
                    return kept[q]
                d=cost[str(size)]
                for q in order:
                    v,stat=z.step(q,ask)
                    need(v==ref[q]and z.all()==kept,'prefix')
                    d[policy+'_cold_or_prefetched_queries']+=1
                    d[policy+'_misses']+=stat[0]
                    d[policy+'_insertions']+=stat[1]
                    d[policy+'_payload_writes']+=stat[6]
                    d['peak_including_root']=max(d['peak_including_root'],stat[4])
                need(z.all()==ref,'complete')
                if body is None:body=z.image[40:]
                need(body==z.image[40:],'policy payload')
                for q in reversed(order):
                    v,t=z.step(q,ask)
                    need(v==ref[q]and t[:2]==(0,0),'reverse hit')
                    d[policy+'_reverse_hits']+=1
                roots.update(z.root)
            d['full_bytes_including_root']+=len(z.image)+32
    need(not archived,'leftover')
    need(all(receipt['results']['Strand'][k]==stats[k]for k in ('YES','IMPOSSIBLE')),'reported totals')
    return dict(parent_sha256=PARENT,ledger_sha256=h(ledger),streams=len(meta),numerical=stats,families=family,cache=cost,roots_sha256=roots.hexdigest())
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
