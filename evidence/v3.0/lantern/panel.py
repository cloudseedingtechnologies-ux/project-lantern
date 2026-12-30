"""EE3 | read sealed inputs and reconstruct every comparison, stdlib only."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import csv,io,sys,runpy,json
R=Path(__file__).resolve().parents[1]
wire,second,fresh,oracle=[runpy.run_path(str(R/f))for f in ('lantern/wire.py','lantern/second.py','lantern/fresh.py','oracle/oracle.py')]
Q=wire['Q'];need=wire['need']
def h(b):return sha256(b).hexdigest()
def stamps():
    f=(R/'lantern/freeze.json').read_bytes()
    record=json.loads((R/'lantern/seed.json').read_bytes())
    for k,v in json.loads(f)['source'].items():need(h((R/k).read_bytes())==v,k)
    need(record['freeze']==h(f),'freeze mismatch')
    return record['seed']
def makefresh():
    out=io.StringIO()
    w=csv.DictWriter(out,['panel','name','raw','q','verdict','words','bits','margin_lo','margin_hi','method'],lineterminator='\n')
    w.writeheader()
    for tag,name,b in fresh['panel'](stamps()):
        for q in Q:w.writerow(dict(panel=tag,name=name,raw=h(b),q=q,**oracle['decide'](b,q)))
    return out.getvalue().encode()
def readref(t):
    ref=defaultdict(dict)
    for r in csv.DictReader(t.decode().splitlines()):
        k=r['raw'];q=int(r['q'])
        need(q not in ref[k],'duplicated address')
        a=tuple(int(i,16) for i in r['words'].split()) if r['words'] else None
        ref[k][q]=r['panel'],r['name'],(r['verdict'],a)
    return ref
def refs(offline):
    t=(R/'oracle/truth.csv').read_bytes()
    u=(R/'lantern/fresh.csv').read_bytes()
    if offline:
        need(oracle['build'](R/'in')==t,'archived primary replay')
        need(makefresh()==u,'fresh primary replay')
    return readref(t),readref(u)
def join(offline=False):
    seen=set()
    for study,ref,it in zip(['archived','fresh'],refs(offline),[oracle['streams'](R/'in'),fresh['panel'](stamps())]):
        for tag,name,b in it:
            uid=h(b)
            need(uid not in seen,'duplicate raw')
            seen.add(uid)
            rec=ref.pop(uid)
            need(sorted(rec)==list(Q) and all(r[:2]==(tag,name) for r in rec.values()),'stream/query identity')
            yield study,tag,name,uid,b,[rec[q][2] for q in Q]
        need(not ref,'extra rows')
def ambiguity(c):
    f=[v for v in c.values() if len(v)>1]
    return dict(groups=len(c),mixed=len(f),forced_holds=sum(sum(v.values()) for v in f),minimum_errors=sum(sum(v.values())-max(v.values())for v in f))
def compare(out,offline):
    orig=(R/'in/originals.csv').read_bytes()
    need(h(orig)=='630dbe00fb608721d5e8fb0cfbd00e7a1a5ca2979f1b2d99124eefb5d88856d1','archived extract')
    D=defaultdict(dict)
    for r in csv.DictReader(orig.decode().splitlines()):
        k=r['raw'],int(r['q'])
        need(r['method']not in D[k],'method key')
        D[k][r['method']]=r
    tar=defaultdict(Counter);meta=[];arms=defaultdict(Counter)
    mixed=defaultdict(lambda:defaultdict(Counter))
    packed=bytearray()
    for study,tag,name,uid,b,rows in join(offline):
        stats=[tar[study],tar[study+'/'+tag]]
        groups=second['groups'](b)
        for i,(v,a) in enumerate(rows):
            q=Q[i]
            try:need(second['check'](groups,q,(v,a))==v,'second')
            except ValueError as exc:raise ValueError((tag,name,q,v,a,str(exc)))from exc
            if v!='HOLD':mixed[study][q,a][v]+=1
            if study=='archived':
                entries=D.pop((uid,q))
                need(set(entries)==({'Factor498','Zero102'} if tag=='Side'else {'Factor498','Zero102','Port32'}),'missing arm')
                for arm,row in entries.items():
                    score=arms[arm]
                    truth='YES' if row['feasible']=='POSSIBLE'else 'IMPOSSIBLE'
                    expect=tuple(int(j,16) for j in row['nearest'].split())
                    need(truth==v and expect==a,'reference mismatch')
                    status=row['result']
                    need(status in (v,'HOLD'),'decision mismatch')
                    score[status]+=1
                    if arm=='Zero102':need(status==v,'original verdict')
                    if status=='YES':
                        delivered=tuple(int(j,16)for j in row['words'].split())
                        if delivered!=a:
                            need(oracle['decide'](b,q,list(delivered))['verdict']=='YES','prior delivery')
                            score['different_delivered_bits']+=1
                            if list(map(oracle['units'],delivered))!=list(map(oracle['units'],a)):score['nonnearest']+=1
                    if arm=='Port32':mixed['Port32 packet digest and q'][q,row['tree']][v]+=1
            for t in stats:
                t[v]+=1;t['calls']+=1
                t['words']+=4 if a is not None else 0
                if a is not None and wire['small'](a):t['small']+=1
        cand=wire['candidates'](rows,uid)
        for k,pkt in cand.items():wire['admit'](pkt,uid,rows)
        pkt=cand['adaptive'];counts={k:len(p)for k,p in cand.items()}
        need(len(pkt)<=312,'cap')
        for i,u in enumerate(rows):
            need(wire['W']['get'](cand['fixed60'][40:-32],i)==u,'direct access')
            if u[0]!='YES':need(wire['answer'](rows,Q[i])[1] is None,'leak')
        meta.append(dict(study=study,tag=tag,name=name,raw=uid,offset=len(packed),mode=pkt[5],packet=h(pkt),**counts))
        packed.extend(pkt)
        for t in stats:
            t['streams']+=1;t.update(counts)
            t['fixed_chosen' if pkt[5]==2 else 'predict_chosen']+=1
            for k in ['dense_zlib9','fixed60_zlib9']:
                t[k+('_better' if len(pkt)>counts[k]else '_equal' if len(pkt)==counts[k]else '_worse')]+=1
    need(not D,'missing requests')
    result=dict(panels=tar,reference_statuses=arms,lossy={k:ambiguity(v)for k,v in mixed.items()},packet_bytes=len(packed),packet_sha256=h(packed))
    out.mkdir(exist_ok=False)
    with (out/'packets.csv').open('x')as f:
        w=csv.DictWriter(f,meta[0].keys(),lineterminator='\n')
        w.writeheader();w.writerows(meta)
    (out/'adaptive.bin').write_bytes(packed)
    (out/'score.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:tar[k]for k in ['archived','fresh']},indent=2))
if __name__=='__main__':compare(Path(sys.argv[1]),'--full'in sys.argv)
