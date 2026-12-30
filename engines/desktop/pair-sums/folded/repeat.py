"""Rotated local CPU comparison on the six published Desktop timing streams."""
from pathlib import Path
import sys,json,gc,statistics
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from evaluation import prepare,ROOT,d,MODES,measured,need
from fold33 import BASIS,graph_size

K=(('initial','coherent',512),('initial','signed',512),('plain','paired',512),
   ('two_cell','paired',512),('original',23301,512),('original',23303,512))


def run(src,reps=6):
    poly,tab,common=prepare(src)
    q=json.loads((HERE/'qualification.json').read_text())
    expected={tuple(v['key']):v for v in q['streams']}
    paths={k:(rs,qs) for k,rs,qs in d.corpus('known',None) if k in K}
    times=[]
    for rep in range(reps):
        for j,key in enumerate(K):
            rs,qs=paths[key]
            offset=(rep+j)%len(MODES)
            order=MODES[offset:]+MODES[:offset]
            row={}
            for mode in order:
                gc.collect()
                records,body,st,frame,sample=measured(mode,rs,qs,poly,tab)
                need(sample['sha256']==expected[key]['output_sha256'] and sample['refused']==0,'answer drift')
                if frame:
                    packet_id='ordinary_sha256' if mode=='ordinary' else 'packet_sha256'
                    need(frame[1].hex()==expected[key][packet_id],'packet drift')
                del records,body,st,frame
                row[mode]=sample
            times.append(dict(repeat=rep,key=key,order=order,ns=row))
    summary={}
    for mode in MODES:
        summary[mode]={}
        for cohort,selected in [('six',K),('ordinary',K[:2]),('paired',K[2:])]:
            med={}
            for kind in ('encode','open','preparation','queries','json_and_hash','total','wall'):
                ns=[sum(t['ns'][mode][kind] for t in times if t['repeat']==r and t['key'] in selected)
                    for r in range(reps)]
                med[kind]=dict(low=min(ns),median=statistics.median(ns),high=max(ns))
            full=med['total']['median']+common['common']+(common['radix_extra'] if mode!='direct' else 0)
            summary[mode][cohort]=dict(calls=72*len(selected),med_total_plus_tables=full,by_phase=med)
    return dict(python=sys.version.split()[0],common_ns=common,reps=reps,discarded_warmups=0,rows=times,
              basis_python_bytes=graph_size(BASIS,set()),table_python_bytes=graph_size(tab,set()),
              important='Tables are shared across calls. Measured work uses full JSON rows and their SHA-256.',
              summary_ns=summary)


if __name__=='__main__':
    out=run(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'sources')
    print(json.dumps(out,sort_keys=True,indent=2))
