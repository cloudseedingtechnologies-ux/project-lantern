"""Reconcile all previous identities and independently certify 338 targeted eta offsets."""
import json,sys,runpy,csv
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path.insert(0,str(HERE))
from planar import need,rows,save
def key(r):return tuple(r[k]for k in ('name','family','raw','index','a','b'))
def join(q,p,b,old):
    mapped={(r['name'],r['raw']):r for r in old}
    for pp in ('grid','repeat','confirm','control','precision','last'):
        B=[r for r in b if r['panel']==pp]
        need(all(((r['name'],r['raw'])in mapped and mapped[r['name'],r['raw']]['band']==r['tree'])for r in B),'previous packet')
        for table,tag,fields in [(q,pp,('before','old_actual','old_cost')),(p,'fresh'if pp=='precision'else pp,('plus','plus_actual','plus_cost'))]:
            if pp=='last' or (pp=='precision'and table is q):continue
            cells={key(r):r for r in table if r['panel']==tag}
            need(set(cells)==set(map(key,B))and len(cells)==len(B),'panel join')
            for r in B:
                prior=cells[key(r)]
                for a,y in zip(('verdict','actual','credits','nearest','feasible'),(*fields,'nearest','feasible'),strict=True):
                    need(prior[a]==r[y],'prior '+pp+' '+y)
def certify(data,root,dst):
    need(__debug__ and not sys.flags.optimize,'assertions')
    written=[]
    for panel,stem,source in [('precision','precision','plus'),('last','band','band'),('draw','ridge','ridge')]:
        base=HOME/(stem+'_challenge')
        mod=runpy.run_path(str(base/'structural.py'))
        gen=runpy.run_path(str(base/'generator.py'))
        key=bytes.fromhex(json.loads((HOME/source/'draw.json').read_bytes())['hex'])
        index={(r['name'],int(r['a']),int(r['b'])):r for r in data if r['panel']==panel}
        diamond=[(a,b)for a in range(-16,17)for b in range(-16,17)if 0<abs(a)+abs(b)<=16]
        sets={'ascent':[(a,b)for a,b in diamond if a+b==1],'descent':[(a,b)for a,b in diamond if a-b==1],
              'fan':[(1,b)for b in range(-3,4)],'tilt':[(a,1)for a in (-5,1,6)],
              'cross':[q for q in diamond if abs(q[0])==1],'parallel':[q for q in diamond if abs(q[1])==1]}
        if panel=='draw':sets.update({fam:[q]for fam,q,_,_ in mod['SPECS']})
        for name,fam,rr in gen['generate'](key):
            for a,b in sets[fam]:
                r=index[name,a,b]
                if panel=='precision':lo,hi=mod['certify'](rr,(a,b));den=10**34
                elif panel=='last':lo,hi=mod['certify'](mod['read_field'](rr,fam),(a,b));den=10**32
                else:lo,hi,_=mod['threshold'](mod['table'](rr),(a,b));den=10**46
                need(lo*hi>0 and lo<=hi and (hi<0)==(r['feasible']=='POSSIBLE'),'edge sign')
                written.append(dict(panel=panel,name=name,family=fam,a=a,b=b,offset_lower=lo,offset_upper=hi,denominator=den,
                        feasible=r['feasible'],before=r['before'],plus=r.get('plus',''),after=r['verdict'],
                        credits=r['credits'],words=r['actual'],raw=r['raw'],proof=r['proof']))
    need(len(written)==338,'edge checks')
    save(dst/'directed.csv',written)
def analyze(root,dst):
    dst.mkdir()
    q,p,b,z=[list(rows(root/k/'ledger.csv'))for k in ('quartz','plus','band','ridge')]
    join(q,p,b,list(rows(root/'ridge'/'previous.csv')))
    certify(b+z,root,dst)
    out=[];by=[];mismatch=[];cost=[]
    for name,data in [('band',b),('ridge',z)]:
        builds=list(rows(root/name/'builds.csv'))
        slots=(('Quartz','before','old_cost'),('Plus','plus','plus_cost'),('Band','verdict','credits')) if name=='band'else (
            ('Band','before','old_cost'),('Ridge','verdict','credits'))
        for g in sorted({r['panel']for r in data}):
            gs=[r for r in data if r['panel']==g]
            for m,k,c in slots:
                ct=Counter(r[k]for r in gs)
                out.append(dict(panel=g,method=m,queries=len(gs),delivered=ct['YES'],excluded=ct['IMPOSSIBLE'],hold=ct['HOLD'],
                  held_feasible=sum(r[k]=='HOLD'and r['feasible']=='POSSIBLE'for r in gs),
                  online=sum(int(r[c])for r in gs),peak=max(int(r[c])for r in gs),
                  gain=sum(r[k]=='YES'and r['before']!='YES'for r in gs),
                  lost=sum(r[k]!='YES'and r['before']=='YES'for r in gs)))
            for line in builds:
                if line['panel']!=g:continue
                rs=[r for r in gs if r['name']==line['name']]
                need(rs and all(r['tree']==line['tree']and r['raw']==line['raw']for r in rs),'identity')
                C=Counter((r['before'],r['verdict'])for r in rs)
                by.append(dict(panel=g,name=line['name'],family=line['family'],prior_or_current_mode=line['kind'],classes=line['classes'],
                   eligible=line['eligible'],covered=line.get('covered',''),bytes=line.get('occupied',''),switch=line.get('switched',''),
                   calls=len(rs),second=sum(int(r['attempts'])==2 for r in rs),yes=sum(r['verdict']=='YES'for r in rs),
                   lost=sum(r['before']=='YES'and r['verdict']!='YES'for r in rs),gains=C['HOLD','YES'],exclusions=C['HOLD','IMPOSSIBLE'],
                   hold=sum(r['verdict']=='HOLD'for r in rs),peak_visits=max(int(r['visits'])for r in rs),
                   credits=sum(int(r['credits'])for r in rs),max_credits=max(int(r['credits'])for r in rs)))
            chosen=[r for r in builds if r['panel']==g]
            pre=sum(int(r.get('base_estimate',r.get('base')))for r in chosen);post=sum(int(r['estimate'])for r in chosen)
            ci=sum(int(r['old_cost'])for r in gs);cf=sum(int(r['credits'])for r in gs)
            cost.append(dict(panel=g,streams=len(chosen),queries=len(gs),before=slots[0][0],after=slots[-1][0],old_setup_est=pre,
                setup_est=post,old_credits=ci,new_credits=cf,added_credits=cf-ci,added_pct=round(100*(cf/ci-1),5),
                old_combined_est=ci+pre,combined_est=cf+post,added_combined_pct=round(100*((cf+post)/(ci+pre)-1),5),
                peak_visits=max(int(r['visits'])for r in gs),peak_credits=max(int(r['credits'])for r in gs)))
            for r in gs:
                if r['verdict']=='YES' and r['actual']!=r['nearest']:
                    mismatch.append({k:r[k] for k in ('panel','name','a','b','actual','nearest','upper','proof')})
    save(dst/'panels.csv',out);save(dst/'streams.csv',by);save(dst/'cost.csv',cost)
    save(dst/'nearest-differences.csv',mismatch)
    select=[{k:r[k]for k in ('panel','name','raw','tree','before','verdict','actual','nearest','feasible','credits','visits','proof')}
          for r in z if r['panel']=='pair'and (r['a'],r['b'])==('1','0')]
    need(len(select)==10,'pairs');save(dst/'opposites.csv',select)
    save(dst/'holds.csv',[r for r in z if r['verdict']=='HOLD'])
    print('Reconciled',len(b),'earlier calls and',len(z),'new calls with 338 auxiliary proofs.')
if __name__=='__main__':analyze(*map(Path,sys.argv[1:]))
