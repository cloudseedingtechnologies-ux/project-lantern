"""Gate all claims by scope and verified identity joins, independently re-sum headlines."""
import sys,math,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
def filt(v,**k):
    return [x for x in v if all(x[a]==str(b)for a,b in k.items())]
def vals(v,fields):
    return {j:sum(int(x[j])for x in v) for j in fields.split()}
def main():
    need(H((P/'SHA256SUMS').read_bytes()).hex()=='39f3b5964c30511ad38c05d46707a023316767bcbf7e0d258957940fe4e68635','parent')
    z={}
    legacy=read('results/legacy.csv')
    for a in legacy:
        old=(P/'results'/(a['panel']+'-'+a['profile']+'.bin')).read_bytes()
        need(H(old).hex()==a['sha256'] and int(a['verified'])==3072,'legacy')
    need(len(legacy)==16,'runs')
    prior=read('results/schedules.csv')
    need(len(prior)==50 and max(int(a['reserved'])for a in prior)<=10624,'cap')
    for a in prior:
        if a['panel']in D['OLD']:need(int(a['served'])==3072,'short')
        need(int(a['offered'])==int(a['served'])+int(a['late'])+int(a['rejected']),'count')
    z['old_per_reader']=vals([r for r in prior if r['panel']in D['OLD'] and r['policy']=='stream384'],'offered YES excluded rejected late')
    z['fresh80']=vals(read('results/final-comparison.csv'),'offered v35_yes v35_no v35_overflow new_yes new_no v36_yes v36_no lost')
    for row in read('results/final-comparison.csv'):
        b=(R/'results'/(row['panel']+'-prior-mask.bin')).read_bytes()
        need(int.from_bytes(b,'little').bit_count()==int(row['v35_yes'])+int(row['v35_no']),'original')
        need(int(row['v35_overflow'])==int(row['new_yes'])+int(row['new_no']),'loss masks')
    priority=read('results/priority.csv')
    for a in priority:
        h,q,n,o=map(int,(a['horizon'],a['cap'],a['offers'],a['opening']))
        need(h==704+(q-704)*769+sum(min(384,(i+1)//2)for i in range(o,1407)),'capacity')
        need(int(a['refused'])==max(0,(n-h+768)//769) and a['old_lost']=='0' and int(a['bytes'])<=10624,'protection')
    z['million_each']=vals(filt(priority,offers=1000000),'offers preserved_answers preserved_exclusions added_answers added_exclusions issued refused old_lost lost_yes ordinary_losses_of_old')
    for n in ('fresh80','million_each'):
        a=z[n]
        if n=='fresh80':need(a['offered']==a['v36_yes']+a['v36_no'] and not a['lost'],n)
        else:need(a['offers']==a['issued']+a['refused'] and not a['old_lost'],n)
    cal=read('results/guarded.csv')
    for gap in (2,4,8,12,16,20,24,32,48,64):
        v=filt(cal,arrival=gap);need(len(v)==2 and not any(int(a['lost'])for a in v),'guard')
        z['projected_gap_'+str(gap)]=vals(v,'eligible old direct direct_lost protected gained lost')
    fire=read('firefly/runs.csv')
    for m in ('warm','cold','tagged'):
        group=[x for x in filt(fire,policy='swap',model=m,extra=0)if x['trace']!='repeat']
        need(len(group)==12,m)
        z['firefly_'+m]=vals(group,'offered protected kept lost added issued total_input')
        if m!='cold':need(z['firefly_'+m]['lost']==0,m)
    for m in ('warm','tagged'):
        v=filt(read('firefly/guard.csv'),model=m,trace='repeat')
        need(len(v)==4 and all(x['first']=='4096' for x in v),'repeat')
        z['repeat_'+m]=vals(v,'offered issued blocked first')
    for a in read('shots/outcomes.csv'):
        if a['reader']=='packed':need(a['on_time']=='32768' and a['signed_sum']=='16578','shots')
    z['timing']=json.loads((R/'results/prices.json').read_bytes())
    dump('summary.json',z)
    for s in ('fresh80','million_each','firefly_warm','repeat_warm'):print(s,z[s])
if __name__=='__main__':main()
