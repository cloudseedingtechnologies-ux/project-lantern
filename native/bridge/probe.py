"""Astra | Which distinctions survive a summary? CPython 3.12, stdlib only."""
from pathlib import Path
import collections,csv,json,hashlib,itertools,sys,runpy,zipfile,lzma
root=Path(__file__).resolve().parent
decide=runpy.run_path(str(root/'intervals.py'))['decide']
def h(x):return hashlib.sha256(x).hexdigest()
def need(v,tag):
    if not v:raise ValueError(tag)
def atlas():
    p,= (root/'atlas').glob('213_*')
    need(h(p.read_bytes())=='87287a940d53d02da33e985da144a33ea583a391736cd77e07ab19aae0dd0020','wave108')
    now=json.loads(p.read_bytes())['datasets']
    w,=(root/'atlas').glob('208_*')
    need(h(w.read_bytes())=='f200bcc881ff66054e645f1ca09bf6b87a9fb4e946203bddc21e2155983395e7','wave107')
    def make(table,old):
        x={}
        for name,u in table.items():
            for row in u['shots']:
                k=(name.rsplit('_',1)[0],u['seed'],row['shot_id' if old else 'id'])
                need(k not in x,'duplicate')
                x[k]=(row['true_obs'],row['fired_flags']) if old else (row['true'],row['flags'])
        return x
    a=make(json.loads(w.read_bytes())['cells_4_circuits_p003'],True)
    b=make(now['paired_w107_2560'],False)
    need(a.keys()==b.keys() and len(a)==2560,'alignment')
    matched=sum(a[i]==b[i] for i in a)
    any_order=sum((collections.Counter((k[:2],a[k])for k in a)&collections.Counter((k[:2],b[k]) for k in b)).values())
    arms=['cs1','cs2','cs3','bnb','lml']
    def measure(group):
        rows=[dict(cell=c,shot=r['id'],truth=r['true'],predictions=[r[i] for i in arms]) for c,data in sorted(group.items()) for r in data['shots']]
        need(len(rows)==2560,'shots')
        dif=[r for r in rows if len(set(r['predictions']))>1]
        # The problem is to distinguish every pair of methods that EVER differ on this cohort.
        def fingerprint(samples):
            return [tuple(r['predictions'][i] for r in samples) for i in range(len(arms))]
        full=fingerprint(rows)
        target=len(set(full))
        best=next(cc for k in range(len(dif)+1) for cc in itertools.combinations(dif,k) if len(set(fingerprint(cc)))==target)
        err=[tuple(i for i,r in enumerate(rows)if p[i]!=r['truth'])for p in full]
        return dict(distinct_output_vectors=target,distinct_error_sets=len(set(err)),error_counts=list(map(len,err)),
                    minimum_positions=len(best),example=best,all_differences=dif)
    return dict(arms=arms,common_keys=len(a),truth_and_flag_matches=matched,incompatible_under_any_within_cell_permutation=len(a)-any_order,
                wave108={k:measure(v)for k,v in now.items()})
def factor(z):
    def get(s):return z.read('Lantern-Desktop-Factor-v1.0.0/'+s)
    def table(s):return list(csv.DictReader(get(s).decode().splitlines()))
    ledger={}
    for tag in ['Four','Seal','Relay']:
        data=json.loads(get('records/ad'+tag+'/streams.json'))
        raw=lzma.decompress(get('records/ad'+tag+'/streams.xz'))
        j='records/j'+tag+'/'
        arms=json.loads(get(j+'receipt.json'))['methods'][5:]
        packs=lzma.decompress(get(j+'packets.xz'))
        logs={(v['name'],int(v['q'])):v for v in table(j+'ledger.csv') if v['method']=='Port32'}
        need(len(data)*len(arms)*15872==len(packs) and len(raw)==len(data)*20480, 'sizes')
        same=collections.defaultdict(list)
        for i,v in enumerate(data):
            addr=(i*len(arms)+arms.index('Port32'))*15872
            pkt=packs[addr:addr+15872]
            inp=raw[i*20480:(i+1)*20480]
            need(h(inp)==v['raw'],'input')
            for q in v['queries']:
                r=logs[v['name'],q]
                need(h(pkt)==r['tree'] and h(inp)==r['raw'] and int(r['m'])==v['m']==7,'match')
                same[pkt,q].append((v['name'],inp,r['feasible'],r['result']))
        examples=[]
        for (pkt,q),members in same.items():
            for left,right in itertools.combinations(members,2):
                if left[2]==right[2]:continue
                pair=[]
                for name,inp,label,status in [left,right]:
                    d=decide(inp,q)
                    need(d['decision']=={'POSSIBLE':'YES','IMPOSSIBLE':'IMPOSSIBLE'}[label] and status=='HOLD','claim')
                    pair.append(dict(name=name,**d))
                need(left[1]!=right[1],'physical inputs')
                examples.append(dict(packet_sha256=h(pkt),query=q,same_nearest_words=pair[0]['nearest_BF16']==pair[1]['nearest_BF16'],pair=pair))
        ledger[tag]=dict(conflicting_packet_query_pairs=len(examples),distinct_stream_pairs=len({tuple(r['name']for r in x['pair'])for x in examples}),
                         same_nearest_word_pairs=sum(x['same_nearest_words']for x in examples),pairs=examples)
    # Extra boundary checks use the samples only.
    ledger['boundary']={n:decide(get('portable/samples/'+n+'.bin'),1)for n in ['refill40','refill57']}
    return ledger
def centered(z):
    r=csv.DictReader(z.read('Lantern-Desktop-Centered-v1.0.0/tables/signed_ticks.csv').decode().splitlines())
    l=list(r)
    a={int(x['tick']) for x in l}
    need(len(l)==len(a) and a=={-t for t in a} and 0 in a and {x['tick_unit']for x in l}=={'2^-149'},'ticks')
    b={int(x['positive_tick_decimal'])for x in csv.DictReader((root/'positive_ticks.csv').read_text().splitlines())}
    def digest(s):return h(b''.join(i.to_bytes(19,'big') for i in sorted(s) if i>0))
    need(digest(a)=='7828f964a01ca7f72ed1b0256ec5592a06a3b10ea595059ea39910f68b584af6' and digest(b)=='0e5929eaf2a9b92c94a936a406b6f0530b96a1128cdc1eaacf26da05c3cb7212','positive pins')
    old=b|{-i for i in b}|{0}
    return dict(earlier=len(old),centered=len(a),both=len(a&old),union=len(a|old),first_gap=next(x for x in range(1,100000) if x not in a|old),example_statuses=collections.Counter(v['example']for v in l))
def main(base):
    result={'QForge':atlas()}
    for t,fn,pin in [('Factor',factor,'0b90facac5a01b3c6de0ee9699d0785fb0f0484f4d6549b14aa34eb9b2799b2b'),('Centered',centered,'dc39f3f53dad44c706a5cda09335970ad9037f5313dcc1e0a390abee2e11e456')]:
        path=base/('Lantern-Desktop-'+t+'-v1.0.0.zip')
        need(h(path.read_bytes())==pin,t)
        with zipfile.ZipFile(path)as z:result[t]=fn(z)
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main(Path(sys.argv[1]))
