"""Check the last high-gain trial from independent synthetic inputs."""
from pathlib import Path
import sys,os,json,random,gzip,hashlib,collections,csv,io
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'capcheck'),str(ROOT/'independent')]
import verify as V
import oracle as O
from verify import need,encode,same
def run(src):
    need(V.sha((ROOT/'receipts/LIVE.sha256').read_bytes())=='385ee3cbed9b30d7ed8c96a65cb167e1678c6e77bcd9ddc1ce046a695803c3d6','program change')
    for line in (ROOT/'receipts/LIVE.sha256').read_text().splitlines():
        h,k=line.split('  ');need(V.sha((ROOT/k).read_bytes())==h,'source changed')
    poly={(r['radius'],r['degree']):r['coefficients_Q32'] for r in json.loads(
          V.a.pin(ROOT/'sources/v22/poly.json','poly.json'))['polynomials']}
    basis=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    raw=gzip.decompress((src/'records.jsonl.gz').read_bytes())
    same(json.loads((src/'lock.json').read_bytes()),dict(n=48,calls=576,uncompressed=V.sha(raw)))
    incoming=iter(map(O.parse,raw.splitlines()))
    results=[];paired={};seals=set();eff={};all_pairs=0
    for seed in range(4801251,4801275):
        offset=seed-4801251
        rr=random.Random(8713211+offset)
        n=0 if offset<8 else 1 if offset<16 else 24
        weights={i:rr.randrange(2,6) for i in rr.sample(range(512),n)}
        rs=[(*row,weights.get(j,1)) for j,row in enumerate(O.rows_for(seed,'paired'))]
        order=list(range(512));random.Random(12731+offset).shuffle(order)
        for tag,ix in (('original',list(range(512))),('permuted',order)):
            block=[rs[i] for i in ix]
            head=(tag,seed,512)
            data=next(incoming)
            s,g,m=V.prepare(head,block,poly)
            # The unweighted reference includes the key in its metadata. The
            # weighted reference and sweep keep it alongside the sealed state.
            same(data['key'],head)
            need('key' not in data['meta'],'duplicate key')
            if m['arm']=='weighted4':same(data['meta'],m)
            else:same(dict(data['meta'],key=data['key']),m)
            wire=O.densify([r[:3] for r in block],'initial')
            vals=[(*rawrow[:4],r[3]) for rawrow,r in zip(wire,block,strict=True)]
            streamkey=O.sha(O.record(sorted(block)))
            qs=[q for q in O.draws(98271+offset,512) if q[2]==16]
            main,extra=data['bounded_proof'];further=iter(extra)
            need(len(qs)==12 and len(data['wide_proof'])==12,'query count')
            for q,old,w,u,trial,proof,wp in zip(qs,data['bounded'],data['wide'],data['usage'],main,data['selected'],data['wide_proof'],strict=True):
                key=head+q[:3];_,T,gain,a,d=q
                x=s.query(key,a,d)
                need(x.key==key and old['id'] not in seals and w['id']==old['id']==u['id']==wp[0],'binding')
                seals.add(old['id'])
                first,z,_=V.verify_one(x,a,d,g,m,trial)
                need(old['old_hex']==x.old==w['old_hex'] and w['seal']==m['seal'],'proposal')
                t=collections.deque([encode(wp)+b'\n'])
                if m['arm']=='weighted4':
                    start=V.W.guard(x,None,V.W.initial(x),x.Z,10)[0]
                    full=V.W.recover(V.Bag(witness=t),x,g,a,d,start)
                else:full=V.A.reconstruct(x,g,m,a,d,t)
                same(w,full[0]);need(not t,'unused wider proof')
                used=first['attempted'];last=trial;more=[];steps=first['rungs']
                if z is None:
                    uid,more=next(further)
                    need(uid==old['id'] and len(more)<=24,'extra')
                    for ids,co in more:
                        need(z is None,'redundant attempt')
                        last=[uid,ids,[[len(ids),co]]]
                        first,z,_=V.verify_one(x,a,d,g,m,last)
                        used+=first['attempted'];steps+=1
                same(first,old);same(last,proof)
                need(used==u['attempted'] and steps==u['proof_count'],'charges')
                rawdata,start=O.problem(vals,q,basis)
                need(start==x.old,'raw starting words')
                box=O.summed(rawdata);truth=O.judge(box,start)
                need(truth['status'] in ('PASS','FAIL'),'unresolved oracle')
                row=dict(key=key,truth=truth['status'],old_lo=truth['lower_ppq'],old_hi=truth['upper_ppq'])
                for model,r,count in [('wide',w,w['attempted']),('bounded',old,used)]:
                    h=r['hex']
                    need((h is None)==(r['method']=='HOLD'),'decision')
                    action='HOLD' if h is None else 'kept' if h==start else 'replaced'
                    test=O.judge(box,h) if h else None
                    if h:
                        need(test['status']=='PASS' and (h==start)==(truth['status']=='PASS') and
                            r['original']==('PASS' if h==start else 'MISS'),'wrong return')
                        if h!=start:need(test['upper_ppq']*200<=10**15,'precision')
                    row[model]=[action,r['terms'],count,None if not test else test['upper_ppq']]
                row['identical']=w['hex']==old['hex']
                strip=lambda packet:None if packet is None else packet[1:]
                ident=encode([data['meta'],x.old,old['hex'],w['hex'],old['terms'],w['terms'],strip(trial),strip(proof),strip(wp),more,used,box])
                if tag=='original':
                    paired[key[1:]]=ident;results.append(row)
                    marker=(streamkey,tuple(a),tuple(gain*r for r in d))
                    if marker in eff:need(eff[marker][0]==ident,'numeric repeat mismatch')
                    else:eff[marker]=(ident,row)
                else:
                    need(paired.pop(key[1:])==ident,'order changed');all_pairs+=1
            need(next(further,None) is None,'unconsumed fits')
    need(not paired and next(incoming,None) is None and len(results)==all_pairs==288,'bad join')
    def summary(items):
        rows={}
        for label in ('bounded','wide'):
            rows[label]=dict(actions=dict(collections.Counter(x[label][0] for x in items)),
                accurate_lost=sum(x['truth']=='PASS' and x[label][0]!='kept' for x in items),
                peak=max(x[label][1] for x in items),last_terms=sum(x[label][1] for x in items),
                attempted=sum(x[label][2] for x in items),
                max_changed_ppq=max((x[label][3] for x in items if x[label][0]=='replaced'),default=None))
        return dict(n=len(items),same_words_or_shared_hold=sum(x['identical'] for x in items),
               originals=dict(collections.Counter(x['truth'] for x in items)),**rows)
    return dict(order_pairs=all_pairs,case_ids=summary(results),effective=summary([r for _,r in eff.values()]),details=results)
if __name__=='__main__':
    os.umask(0o077)
    result=run(ROOT/'live/test' if len(sys.argv)==1 else Path(sys.argv[1]))
    print(json.dumps(result,sort_keys=True,indent=2))
