import csv,io,hashlib,json,lzma,sys
from collections import Counter
from pathlib import Path
def need(x):
    if not x:raise ArithmeticError('evidence mismatch')
def sha(x):return hashlib.sha256(x).hexdigest()
def js(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def parse(b):
    rows=list(csv.DictReader(io.StringIO(b.decode())))
    a={t['key']:t for t in rows}
    need(len(a)==len(rows))
    return a
names='pair main rotated probe gram final prefix'.split()
def report(data,contact):
    v={k:parse(data[k])for k in names}
    a={k:t for study in names[:4] for k,t in v[study].items()}
    g,h,p=v['gram'],v['final'],v['prefix']
    c={x['key']:x for x in contact}
    need(len(a)==9958 and len(p)==10034 and len(g)==len(h)==10030)
    need(set(g)==set(h)==set(p)-set(c) and len(c)==4)
    need(set(a)==set(k for k,x in p.items()if x['study']in names[:4]))
    table=[]
    for k,t in p.items():
        feas=int(t['truth']);study=t['study']
        need(int(t['pass'])==feas)
        item=dict(study=study,feasible=feas,old=None,atlas=None,simplex=None,gram=None,tight=None,prefix=int(t['pass']))
        if k in h:
            y,z=h[k],g[k]
            need(int(y['truth'])==feas and y['z_hash']==t['words_hash']==sha(bytes.fromhex(z['words'])))
            item.update(tight=int(y['signed']),gram=int(z['gram']))
        if k in a:
            r=a[k]
            need(r['key']==k and int(r['feasible'])==feas and int(r['slots'])<=12 and int(r['iterations'])<=699)
            need(r['nearest']==r['poly_words']==r['symbolic_words']==r['old_words']==g[k]['words'])
            need((int(r['atlas_mask'])==127)==bool(int(r['symbolic'])) and (int(r['poly_mask'])==127)==bool(int(r['poly'])))
            if g[k]['route']!='identity':need(g[k]['mask']==r['poly_margin_hash'])
            item.update(old=int(r['old']),atlas=int(r['symbolic']),simplex=int(r['poly']),family=r['family'])
        elif k in c:
            need(feas==int(c[k]['feasible']))
            item.update(atlas=int(c[k]['atlas']),tight=int(c[k]['tiered']))
        else:
            need(study=='curve')
            lbl=g[k]['label'];need(lbl.endswith('_feasible'+str(feas)))
            item.update(atlas=int(lbl.split('_atlas')[1][0]),simplex=int(lbl.split('_simplex')[1][0]))
        need(all(val is None or 0<=val<=feas for m,val in item.items()if m not in ('study','family')))
        table.append(item)
    result=io.StringIO();w=csv.writer(result,lineterminator='\n')
    cols=['feasible','old','atlas','simplex','gram','tight','prefix']
    w.writerow(['scope','n',*cols,'infeasible'])
    def emit(label,r):
        z=[sum(x[k]for x in r) if all(x[k]!=None for x in r) else ''for k in cols]
        w.writerow([label,len(r),*z,len(r)-z[0]])
    for study in ['pair','main','rotated','probe','curve','contact']:
        emit(study,[x for x in table if x['study']==study])
    emit('all',table)
    for j in ('endpoint','dyadic','rim','interior'):
        emit('probe '+j,[x for x in table if x['study']=='probe' and x['family'].startswith(j+'_')])
    meta=dict(sizes={k:dict(bytes=len(data[k]),sha256=sha(data[k]))for k in names},
        total=len(p),route_counts=dict(Counter(t['route'] for t in p.values())),
        feasible=sum(x['feasible']for x in table),
        first_simplex_lost=[r['key']for r in a.values() if r['feasible']!=r['poly']],
        primary_peaks={m:max(int(x[m])for x in a.values())for m in ['slots','iterations','old_iterations','atlas_sidebits','atlas_coeffbits','poly_sidebits','poly_coeffbits']},
        ordered_input_hash=sha(b''.join(bytes.fromhex(k)for k in p)),
        repeated_zero_divmods_saved=3*sum(t['route']=='zero'for t in a.values()),
        matched_words=64*len(a))
    return result.getvalue().encode(),js(meta)
if __name__=='__main__':
    out=Path(sys.argv[1])
    data={k:(out/({'pair':'pair2','main':'main2'}.get(k,k)+'.csv')).read_bytes() for k in names}
    a,b=report(data,json.loads(Path('evidence/contact.json').read_text()))
    print(a.decode(),flush=True)
    with open('Lantern_v2_8_Results.csv','xb') as o:o.write(a)
    with open('evidence/metrics.json','xb') as o:o.write(b)
    for k in names:
        with open('evidence/'+k+'.csv.xz','xb') as o:o.write(lzma.compress(data[k],preset=3))
