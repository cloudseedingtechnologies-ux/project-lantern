"""Optional cross-check of the six original Split ledgers from the unchanged Carry ZIP."""
from pathlib import Path
import csv, hashlib, importlib.util, io, json, lzma, sys, zipfile
from collections import Counter

HOME=Path(__file__).resolve().parent

def local(k):
    spec=importlib.util.spec_from_file_location('_split_'+k, HOME/(k+'.py'))
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def check(path, write):
    c=local('source_check')
    need,sha=c.need,c.sha
    need(path.stat().st_size==82582010 and sha(path.read_bytes())==c.SHA,'archive')
    b=local('baseline')
    need(sha(b.initialize())=='d2b414ade74de30f2a099662fc0ae2fc1baad64b52cfaf2acb8e6ac37a34d8d6','public table')
    root=c.ARCHIVE+'/'
    panels={}
    records=hashlib.sha256()
    totals=Counter()
    with zipfile.ZipFile(path)as z:
        c.inventory(z,root,c.INDEX,1048)
        for key in ('shistory','sdev','sfresh','sblind','switness','squest'):
            folder=root+'records/'+key+'/'
            def plain(s):
                return lzma.decompress(z.read(folder+s+'.xz'))
            ledger=csv.DictReader(io.StringIO(plain('ledger.csv').decode()))
            builds=plain('builds.jsonl').splitlines()
            block=plain('packets.bin')
            need(len(block)==36352*len(builds),'packet size')
            stat=Counter()
            for i,entry in enumerate(builds):
                meta=json.loads(entry)
                raw=block[36352*i:36352*i+20480]
                original=block[36352*i+20480:36352*(i+1)]
                state=b.prepare_wire(raw)
                info=b.describe(state)
                need(sha(raw)==meta['raw'] and state.packet==original and info['packet']==meta['trees']['Split'],'binding')
                need(info['setup']==meta['charges']['Split'] and
                     all(info[k]==meta['build']['Split'][k] for k in ('tails','route','bits')),'preparation')
                stat.update(streams=1,setup=info['setup'],raw_reads=info['raw_reads'],seal_public=info['public_reads'])
                for j in range(1,meta['queries']+1):
                    r=next(ledger)
                    need(int(r['index'])==j and r['seal']==sha(entry) and all(r[k]==meta[k] for k in ('raw','panel','name')), 'request')
                    a,bb=int(r['a']),int(r['b'])
                    m=b.ask(state,a,bb)
                    actual=tuple(int(s,16) for s in r['Split_actual'].split())
                    need(b.ask_plain(state,a,bb)==(r['Split_vote'],actual)==(m['decision'],tuple(m['words'])),'words')
                    need(m['route']==r['Split_action'] and
                         all(m[k]==int(r['Split_'+p]) for k,p in [('credits','cost'),('attempts','tries'),('public_reads','rom'),('visits','visits'),('bits','bits')]),'charges')
                    stat.update(calls=1,credits=m['credits'],visits=m['visits'],public_reads=m['public_reads'])
                    stat[m['decision']]+=1
                    row=dict(name=meta['name'],panel=key,wire=meta['raw'],query=m,**info)
                    records.update(c.canonical(row))
                    if write:
                        sys.stdout.buffer.write(c.canonical(row))
            need(next(ledger,None) is None,'extra calls')
            panels[key]=dict(stat)
            totals.update(stat)
    need([totals[k] for k in ('streams','calls','YES','IMPOSSIBLE','HOLD','credits','setup')]==
         [125,61499,59381,2118,0,11225069,312403053],'all historical totals')
    return dict(status='PASS', archive=c.SHA, panels=panels, totals=dict(totals), records=records.hexdigest(),
                harness=sha((HOME/'baseline.py').read_bytes()), verifier=sha(Path(__file__).read_bytes()))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--rows",action="store_true",help="Send all rows as JSON lines to stdout and summary to stderr.")
    args=p.parse_args()
    print(json.dumps(check(args.archive,args.rows),sort_keys=True,indent=2),file=sys.stderr if args.rows else sys.stdout)
