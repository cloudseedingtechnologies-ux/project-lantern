"""Extract refusal diagnostics from the independently replayed extra run."""
import sys,json,argparse,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as q
from audit import a,need,ROOT,words

def report(src,seeds,directory):
    poly={(c['radius'],c['degree']):c['coefficients_Q32'] for c in json.loads(
        a.pin(src/'v22/poly.json','poly.json'))['polynomials']}
    raw=seeds.read_bytes()
    orig=json.loads((Path(__file__).resolve().parent/'receipt.json').read_bytes())['challenge']
    db=q.open_set(directory,'hybrid')
    need(q.sha(raw)==orig['seeds_sha256'] and
         tuple(orig['runs']['hybrid']['inputs'][k] for k in ('states','decisions','witness_uncompressed'))==db.pins,'receipt drift')
    answers={}
    for line in db.records:
        d=json.loads(line)
        if d['method']=='HOLD':
            need(d['hex'] is None,'unexpected vector')
            answers[tuple(d['key'])]=d
    seen={}
    by_order={}
    for prefix,rs,qs in q.additional(json.loads(raw)):
        if not any(k in answers for k,_,_ in qs):continue
        st=a.Stream(prefix,rs,poly)
        geo=q.geometry(st)
        meta=q.bind(geo,'angular' if len(geo.G)==1 else 'precision200')
        for key,u,d in qs:
            if key not in answers:continue
            x=st.query(key,u,d)
            row=answers.pop(key)
            uid=q.seal([meta['seal'],key,u,d,x.qm,x.D,x.old])
            need(uid==row['id'] and row['old_hex']==x.old and row['seal']==meta['seal'],'identity')
            status,lo,hi=a.DenseBox(x).check(x.Z,10)
            item=dict(key=key[1:],old_dense=status,old_error_ppq=[lo,hi],old_guard=row['original'],terms=row['terms'])
            if key[0]=='original':seen[key[1:]]=item
            else:need(item==seen[key[1:]],'permutation')
            by_order.setdefault(key[1:],{})[key[0]]=uid
        st.polyvalue.cache_clear()
    counts=collections.Counter((x['old_dense'] for x in seen.values()))
    need(not answers and all(len(v)==2 for v in by_order.values()) and counts=={'PASS':3,'MISS':20},'refusal count')
    return [dict(v,ids=by_order[k]) for k,v in sorted(seen.items())]
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('sources',type=Path,nargs='?',default=ROOT/'sources')
    p.add_argument('--seeds',type=Path,default=ROOT/'confirm/streams.json')
    p.add_argument('--rows',type=Path,default=ROOT/'confirm/new')
    args=p.parse_args()
    for row in report(args.sources,args.seeds,args.rows):
        print(q.encode(row).decode())
