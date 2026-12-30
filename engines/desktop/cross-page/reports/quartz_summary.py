"""Matched finite preparation costs, exact four-word preservation, stress controls."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,csv,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from planar import save,rows,need
M=['All544','Active','QuartzDense','Quartz']
def key(r):return tuple(r[k]for k in ('name','family','raw','index','a','b'))
def summary(root,dest):
    dest.mkdir()
    builds=list(rows(root/'quartz/builds.csv'))
    records=list(rows(root/'quartz/ledger.csv'))
    tags=['grid','repeat','confirm'];all_panels=tags+['all','control']
    aggregates=[];credits=[];comp=[];gaps=[]
    for p in tags:
        original={key(r):r for r in rows(root/('atlas'+p)/'ledger.csv')}
        B={r['name']:r for r in rows(root/('atlas'+p)/'builds.csv')}
        selected=[r for r in records if r['panel']==p]
        need(len(selected)==len(original)==4352 and {key(r)for r in selected}==set(original),'join')
        for b in builds:
            if b['panel']==p and b['method']=='All544':
                prior=B[b['name']]
                need(b['tree']==prior['tree']and b['estimated']==prior['credits']and b['raw']==prior['raw'],'build receipt')
        for r in selected:
            u=original[key(r)]
            for a,b in [('before','verdict'),('old_actual','actual'),('old_cost','credits'),('nearest','nearest'),
                 ('feasible','feasible'),('original_tree','tree')]:
                need(r[a]==u[b],('prior alignment',p,a,b))
    for p in all_panels:
        filt=lambda r:r['panel']in tags if p=='all'else r['panel']==p
        rs=[r for r in records if filt(r)]
        bs=[r for r in builds if filt(r)]
        cnt=Counter(r['verdict']for r in rs)
        row=dict(panel=p,calls=len(rs),delivered=cnt['YES'],infeasible=cnt['IMPOSSIBLE'],holds=cnt['HOLD'],
            possible_holds=sum(r['verdict']=='HOLD'and r['feasible']=='POSSIBLE'for r in rs),
            retained=sum(r['actual']and r['actual']==r['old_actual']or False for r in rs),
            changed=sum(int(bool(r['actual']and r['old_actual'])and r['actual']!=r['old_actual'])for r in rs),
            losses=sum(r['verdict']!='YES'and r['before']=='YES'for r in rs),
            gain=sum(r['verdict']=='YES'and r['before']!='YES'for r in rs),
            different_status=sum(r['verdict']!=r['before']for r in rs),
            nearest=sum(r['actual']==r['nearest']for r in rs),same_credits=sum(r['credits']==r['old_cost']for r in rs),
            max_credits=max(int(r['credits'])for r in rs),max_relative_bound=max(float(r['upper'])for r in rs if r['upper']))
        aggregates.append(row)
        bases={r['name']:r for r in bs if r['method']=='All544'}
        refs={(r['panel'],r['name']):r for r in bs if r['method']=='All544'}
        for m in M:
            vs=[r for r in bs if r['method']==m]
            need(len(vs)==len(refs),'build count')
            ev=[refs[v['panel'],v['name']]for v in vs]
            bill=sum(int(v['estimated'])for v in vs);b0=sum(int(v['estimated'])for v in ev)
            q=sum(int(r['credits'] if m.startswith('Quartz')else r['old_cost'])for r in rs)
            total=bill+q
            orig=b0+sum(int(r['old_cost'])for r in rs)
            credits.append(dict(panel=p,method=m,builds=len(vs),same_packets=sum(v['tree']==o['tree']for v,o in zip(vs,ev)),
                  charged_setup_estimate=bill,aux_rom_bytes=sum(int(v['rom'])for v in vs),raw_bytes=sum(int(v['raw_bytes'])for v in vs),
                  online=q,combined_estimate=total,setup_saving_pct=round(100*(1-bill/b0),5),combined_saving_pct=round(100*(1-total/orig),5),
                  worst_setup=max(int(v['estimated'])for v in vs),
                  dearer=sum(int(v['estimated'])>int(o['estimated'])for v,o in zip(vs,ev)),
                  max_loss_vs_old=max(int(v['estimated'])-int(o['estimated'])for v,o in zip(vs,ev))))
    for k in ('grid','repeat','confirm'):
        for r in builds:
            if r['panel']!=k or r['method']!='Quartz':continue
            ds={u['method']:u for u in builds if u['panel']==k and u['name']==r['name']}
            comp.append(dict(panel=k,name=r['name'],raw=r['raw'],nx=r['nx'],ny=r['ny'],same_packet=int(r['tree']==ds['All544']['tree']),
              **{t:ds[t]['estimated']for t in M}))
    gaps=[r for r in records if r['family']in ('threshold','zero-screen')or r['verdict']!=r['before']]
    for fn,data in [('results',aggregates),('effort',credits),('streams',comp),('thresholds',gaps)]:save(dest/(fn+'.csv'),data)
    print(aggregates[3])
if __name__=='__main__':summary(*map(Path,sys.argv[1:]))
