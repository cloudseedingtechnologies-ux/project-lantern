"""Independent second reading of the actual (not canned) 132 marked trials."""
from pathlib import Path
import sys,runpy,csv,json
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'halo'))
import panel as h
from panel import need,sha,put
V=runpy.run_path(str(ROOT/'halo_challenge/verify.py'))
def main(src,out):
    out.mkdir(mode=0o700)
    info=json.loads((src/'summary.json').read_bytes())
    need(info['status']=='PASS'and info['draw']==sha((ROOT/'halo/draw.json').read_bytes()),'draw')
    need(all(sha((src/f).read_bytes())==k for f,k in info['digests'].items()),'ledger')
    data=list(h.inputs('blind'));audit=[];notes={};seen=set();n=0
    records={}
    with (src/'ledger.csv').open()as f:
        for key,r in enumerate(csv.DictReader(f),1):
            label=r['name'],int(r['a']),int(r['b'])
            need(label not in records,'id')
            records[label]=r
    need(len(records)==5440,'count')
    for j,(family,targets)in enumerate(V['EXPECTED'].items()):
        pair=data[j*2:j*2+2];phys=[];bind=[]
        for panel,name,kind,rows,qs,tar in pair:
            need(kind==family and set(tar)==targets and set(qs)==V['GRID'],'independent addresses')
            raw=sha(h.reader.pack(rows))
            phys.append(rows);bind.append((name,raw))
            for a,b in qs:
                r=records[name,a,b]
                need(r['raw']==raw and int(r['target'])==int((a,b)in targets),'target join')
        notes[family]=V['controls'](family,phys,list(map(V['inspect'],phys)))
        signs={}
        for a,b in sorted(targets):
            q=a,b
            tabs=[V['buckets'](rows,q)for rows in phys]
            order=V['difference_order'](tabs)
            need(order==V['ORDERS'][family],'multiplicity')
            results=list(map(V['certify'],tabs))
            need(results[0][0]*results[1][0]<0,'opposite')
            signs[q]=results[0][0]>0
            changes=sum(x!=y for x,y in zip(results[0][2],results[1][2],strict=True))
            need(changes==(3 if family=='prism'else 0),'nearest')
            for (name,raw),rows,res in zip(bind,phys,results,strict=True):
                V['crosscheck'](rows,q,res)
                l,u,w,edge=res
                r=records[name,a,b]
                actual=tuple(h.C['unit'](int(x,16))for x in r['nearest'].split())
                need(actual==w and r['feasible']==('POSSIBLE'if u<0 else'IMPOSSIBLE'),'truth change')
                need(int(r['eta_delta_lower'])*V['PRINT']<=u*int(r['den']) and
                     int(r['eta_delta_upper'])*V['PRINT']>=l*int(r['den']),'disjoint margins')
                audit.append(dict(family=family,name=name,raw=raw,a=a,b=b,order=order,changed=changes,
                      nearest=r['nearest'],feasible=r['feasible'],lower=l,upper=u,scale=V['PRINT'],event=r['event']))
        need(all(signs[q]!=signs[(-q[0],-q[1])]for q in signs),'negation')
    need(len(audit)==132,'checks')
    with (out/'paired.csv').open('x',newline='')as g:
        w=csv.DictWriter(g,fieldnames=list(audit[0]));w.writeheader();w.writerows(audit)
    put(out/'receipt.json',dict(status='PASS',hash=sha((out/'paired.csv').read_bytes()),draw=info['draw'],
         counts=Counter(r['feasible']for r in audit),notes=notes,pairs=len(audit)//2))
    print('PASS',len(audit),'physical comparisons and decimal cross-checks')
if __name__=='__main__':
    need(sys.flags.isolated and __debug__ and sys.flags.no_site,'-IBS')
    main(*map(Path,sys.argv[1:]))
