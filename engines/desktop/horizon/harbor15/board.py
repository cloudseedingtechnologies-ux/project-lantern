"""Compare all supplemental proof readers including Harbor post-draw over the same physical requests.
Results are per panel. Rebuild signed nearestness from a third raw-wire reference
on Arc, Summit and Valley without trusting prepared words or interval metadata.
"""
from pathlib import Path
from collections import defaultdict,Counter
from contextlib import ExitStack
import sys,hashlib,json,lzma,csv,runpy
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'delivery10'))
import tables as T
from tables import need,inventory,sha,write_csv
ref=runpy.run_path(str(R/'sky_referee/verify.py'))

def compare(p,ps,raw,entry):
    start,c=ref['project'](raw,entry['q'])
    d,xs=ref['sum_bounds'](c,ps)
    near,ties,zeros=zip(*(ref['nearest'](x,d,c,j)for j,x in enumerate(xs)))
    ok=ref['pass10'](xs,d,near)
    expected=(ref['text'](near),ok,sum((1<<i)*k for i,k in enumerate(ties)),sum((1<<i)*k for i,k in enumerate(zeros)))
    need((entry['nearest'],entry['truth']=='POSSIBLE',entry['ties'],entry['zeros'])==expected,'Q2048')
    for item in p.values():
        ref['compare'](item,xs,d,near,ok)
    return dict(physical=1,signed_words=4,answers=len(p),
        exact_zero=int(all(zeros)),ties=sum(ties),negative_underflow=near.count(32768))
def fields(u):
    ok=u['y']=='YES';strict=u['y']=='IMPOSSIBLE';hold=u['y']=='HOLD'
    return dict(accurate=int(ok),strict=int(strict),hold=int(hold),proof=u['cert'],
        nearest=int(ok and not u['mismatch']),numerical=u['miss'],sign=u['sign'],credits=u['v'],read=u['b'])
def stage(src,name,rawref,rows,changes,pending,proof,receipts):
    eager=name in ('sky','valley')
    suffixes=['f','z','q','rv','y','td','ha']+(['ye']if eager else [])
    dirs={k:src/(k+name)for k in suffixes}
    block={k:inventory(d)for k,d in dirs.items()}
    pins={k:sha(d/'receipt.json')for k,d in dirs.items()}
    need(block['z']['parent']==pins['f']and all(block[k]['sources']==[pins['f'],pins['z']]for k in ('q','rv')),'prior')
    need(all(block[k]['sources']==[pins[a]for a in ('f','z','q','rv')]for k in suffixes[4:]),'supplement')
    receipts[name]=pins
    high=name in ('valley','sky','arcs','breakwater')
    panel='history' if name.startswith('pa')else name
    with ExitStack()as s:
        streams={k:map(json.loads,(d/'streams.jsonl').read_text().splitlines())for k,d in dirs.items()}
        physical=s.enter_context(lzma.open(dirs['f']/'wires.xz'))
        series={k:map(json.loads,s.enter_context(lzma.open(d/('ledger.jsonl.xz'if k=='f'else'calls.jsonl.xz'))))for k,d in dirs.items()}
        for heads in zip(*streams.values(),strict=True):
            m=dict(zip(suffixes,heads));head=m['f']
            raw,h=ref['read'](physical)
            uid=head['id'];family=head['family'];H=head['planner']['horizon']
            need(all(v['raw']==h and v['id']==uid for v in heads),'wire')
            methods={'Shore':m['q'],'Ripple':m['rv']}
            for k,label in [('y','Seam'),('td','Tide'),('ha','Harbor'),('ye','Eager')]:
                if k in m:
                    methods[label]=m[k]['Shore'];methods[label+'64']=m[k]['Ripple']
            ctr=defaultdict(Counter);pk=defaultdict(Counter)
            for ordinal in range(1,H+1):
                a={k:next(v)for k,v in series.items()}
                base=a['f'];q=base['q']
                need(all((v['id'],v['q'],v['i']if 'i'in v else v['index'])==(uid,q,ordinal)for v in a.values()),'key')
                data={'Shore':a['q'][m['q']['route']],'Ripple':a['rv'][m['rv']['route']]}
                for k,label in [('y','Seam'),('td','Tide'),('ha','Harbor'),('ye','Eager')]:
                    if k in m:
                        data[label]=a[k]['Shore'];data[label+'64']=a[k]['Ripple']
                if high:
                    proof[panel].update(compare(dict(data,prior=a['z'][m['z']['route']],dense=a['z']['Horner']),rawref,raw,base))
                for tag,x in data.items():
                    k='Ripple' if tag in ('Ripple','Seam64','Tide64','Harbor64','Eager64') else 'Shore'
                    y=data[k]
                    now=fields(x);old=fields(y)
                    need(x['v']<=24576 and x['width']<=1023 and x['mult']<=511 and x['visits']<=15 and x['attempts']<=10,'limits')
                    need(x['y']=='HOLD'or(x['y']=='YES')==(base['truth']=='POSSIBLE'),'accuracy')
                    need((x['y']=='YES')==bool(x['w'])and T.masks(x['w'],base['nearest'])==x['mismatch']
                        and not (x['mismatch']&~x['risk'])and x['cert']==int(x['y']=='YES'and not x['risk']),'claims')
                    c=ctr[tag];c.update(now)
                    c['reused']+=int(bool(x.get('reuse')))
                    if name in ('sky','valley','arcs','breakwater'):
                        need('cuts'in x and len(x['cuts'])==2 and not x.get('reuse'),'probes')
                    c['probes']+=int('cuts'in x)
                    c['fallback']+=int(methods[tag]['route']=='Horner')
                    for g in ('accurate','strict','proof','nearest'):
                        c[g+'_gain']+=max(0,now[g]-old[g])
                        c[g+'_loss']+=max(0,old[g]-now[g])
                    c['changed']+=int(x['y']==y['y']=='YES'and x['w']!=y['w'])
                    for g in ('v','width','mult','visits','attempts'):pk[tag][g]=max(pk[tag][g],x[g])
                    if x['risk']or x['y']=='HOLD'or (x['y'],x['w'],x['risk'])!=(y['y'],y['w'],y['risk']):
                        rec=dict(panel=panel,id=uid,i=ordinal,a=q[0],b=q[1],family=family,truth=base['truth'],nearest=base['nearest'],
                            method=tag,decision=x['y'],words=x['w'],risk=x['risk'],mismatch=x['mismatch'],query=x['v'],
                            prior=k,prior_y=y['y'],prior_words=y['w'],prior_risk=y['risk'],prior_query=y['v'])
                        changes.append(rec)
                        if tag in ('Tide','Tide64','Harbor','Harbor64')and (x['risk']or x['y']=='HOLD'):pending.append(rec)
            for key,b in methods.items():
                core='Ripple' if key.endswith('64')or key=='Ripple'else'Shore'
                book=b.get('details')or{}
                stripe=book.get('stripe')or{}
                ray=book.get('crest')or{}
                chosen=b['route'];c=ctr[key]
                need(chosen==methods[core]['route']and c['accurate']+c['hold']+c['strict']==H,'policy')
                bank={'Shore':'B','Ripple':'R','Horner':'S'}[chosen]
                lead=methods[core]
                extra=b['setup']-lead['setup']
                need(extra==book.get('dispatch',0)+stripe.get('fee',0)+ray.get('additional',0),'setup delta')
                need(book.get('relation',0)<=96 and book.get('supplement',0)<=1400000,'shape')
                cost=T.PRICE[bank]+b['setup']+c['credits']
                before=T.PRICE[bank]+lead['setup']+ctr[core]['credits']
                ext=dict(id=uid,raw=h,family=family,panel=panel,method=key,engine=core,route=chosen,bank=bank,
                    calls=H,packet=b['binding']['packet'],setup=b['setup'],setup_bytes=b['reads'],init=T.PRICE[bank],
                    dispatch=book.get('dispatch',0),new_ray_cost=ray.get('additional',0),stripe_cost=stripe.get('fee',0),
                    extra_setup=extra,extra_query=c['credits']-ctr[core]['credits'],total=cost,cold_delta=cost-before,
                    reads=b['reads']+c['read'],byte_delta=b['reads']+c['read']-lead['reads']-ctr[core]['read'],
                    ray_status=ray.get('status',''),stripe_status=stripe.get('status',''),
                    basis=stripe.get('notes',{}).get('basis',''),changed_packet=int(b['binding']['packet']!=lead['binding']['packet']),
                    peak_relation=book.get('relation',0),peak_prefix=book.get('used',0),
                    peak_search=book.get('supplement',0),**c,**{'peak_'+j:k for j,k in pk[key].items()})
                rows.append(ext)
        need(not physical.read() and not any(next(v,None)for v in series.values()),'extra input')
def summary(key,parts):
    skip=set('id raw family panel method engine route bank packet ray_status stripe_status basis'.split())
    res=dict(key)
    for k in parts[0]:
        if k not in skip:
            res[k]=(max if k.startswith('peak_') else sum)(r[k]for r in parts)
    res['batches']=len(parts)
    res['per_bank']=res['total']-res['init']+sum(T.PRICE[n] for n in {s['bank']for s in parts})
    res['free_init']=res['total']-res['init']
    res['streams_cheaper']=sum(s['cold_delta']<0 for s in parts)
    res['streams_costlier']=sum(s['cold_delta']>0 for s in parts)
    return res
def main(src,out,*subs):
    names=subs or T.ORDER+['valley','breakwater']
    out.mkdir(mode=0o700)
    p=ref['powers']()
    rows=[];changed=[];open_proofs=[];proof=defaultdict(Counter);receipts={}
    for k in names:
        stage(src,k,p,rows,changed,open_proofs,proof,receipts)
        print(k,file=sys.stderr,flush=True)
    write_csv(out/'streams.csv',rows)
    if changed:write_csv(out/'changes.csv',changed)
    if open_proofs:write_csv(out/'remaining.csv',open_proofs)
    indx=defaultdict(list);by=defaultdict(list)
    for r in rows:
        indx[r['panel'],r['method']].append(r)
        by[r['panel'],r['method'],r['family']].append(r)
    bills=[summary(dict(panel=k,method=m),g)for (k,m),g in sorted(indx.items())]
    write_csv(out/'totals.csv',bills)
    write_csv(out/'families.csv',[summary(dict(panel=k,method=m,family=f),g)for(k,m,f),g in sorted(by.items())])
    receipt=dict(sources=receipts,files={p.name:sha(p)for p in sorted(out.iterdir())},
                 independent=proof,remaining=len(open_proofs),reported_rows=len(rows))
    z=json.dumps(receipt,sort_keys=True,indent=2)+'\n'
    with (out/'receipt.json').open('x')as f:f.write(z)
    print(z,end='')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
