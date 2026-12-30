"""Per-geometry counts and actual computational work. No assumptions on throughput."""
import io,csv,json,hashlib
from collections import defaultdict,Counter
from fractions import Fraction as F
from pathlib import Path
from statistics import median
def csvdata(rows):
    f=io.StringIO()
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return f.getvalue()
def run():
    parts=defaultdict(list);digests={};out=[];mats=[];bad=[]
    six={r['row']:r for r in map(json.loads,open('six.jsonl'))}
    analyses={};allstats=[]
    for data in ['original','blind']:
        h=hashlib.sha256()
        rows=csv.DictReader(open(data+'-campaign.csv'))
        cnt=Counter();inc={};cases=defaultdict(dict);runtime=0;worst=0;rss=0;worstcase=None
        labels=list(map(json.loads,open(data+'-truth.jsonl')))
        for r in rows:
            h.update((','.join(r[k] for k in rows.fieldnames[:-3])+'\n').encode())
            a=int(r['row']);lab=labels[a-1]
            assert int(r['D'])==lab['D'] and int(r['exact'])==lab['exact']
            assert not int(r['unsafe']) and (not r['gap'] or F(r['gap'])>=0)
            if r['method']!='legacy':assert int(r['peak'])<=int(r['B'])
            if r['upper']:assert int(r['pass'])==(F(r['upper'])<=0)
            key=r['method'],int(r['B']);cnt[key]+=1
            runtime+=int(r['cpu_ns']);rss=max(rss,int(r['rss_kib']))
            if int(r['cpu_ns'])>worst:
                worst=int(r['cpu_ns']);worstcase=[key,a,r['geometry'],r['n']]
            for g in ('all',r['geometry']):parts[(data,g,*key)].append(r)
            if r['B']=='256':cases[a][r['method']]=r
            if data=='original' and a in six and r['B']=='256':
                if a not in analyses:analyses[a]=dict(six[a])
                analyses[a]['method_'+r['method']]=r['upper']
        assert set(cnt.values())=={240} and len(cnt)==26*7
        digests[data]=h.hexdigest()
        allstats.append(dict(dataset=data,evaluations=sum(cnt.values()),cpu_s=runtime/1e9,
                             max_cpu_ns=worst,worst=worstcase,process_peak_rss_kib=rss))
        for i,byname in sorted(cases.items()):
            # Earliest success and union, exact minimum over independently valid upper bounds.
            for chain in [('base','global','two','four','eight','exact'),('base','select','graph')]:
                best=None
                for name in chain:
                    val=F(byname[name]['upper'])
                    prev=best;best=val if best is None else min(best,val)
                    if prev is not None and val>prev:
                        bad.append(dict(dataset=data,row=i,stage=name,previous=str(prev),fresh=str(val),
                                        retained=str(best),lost_pass=int(prev<=0<val)))
    for (dataset,geometry,method,B),rs in parts.items():
        total=lambda k:sum(int(r[k]) for r in rs)
        top=lambda k:max(int(r[k]) for r in rs)
        n=len(rs);safe=sum(int(r['exact'])<=0 for r in rs)
        gaps=[F(r['gap']) for r in rs if r['gap']]
        cpu=[int(r['cpu_ns']) for r in rs]
        out.append(dict(dataset=dataset,geometry=geometry,method=method,B=B,cases=n,safe=safe,
          accepted=total('pass'),held_safe=safe-total('pass'),unsafe=total('unsafe'),
          finite=len(gaps),sum_gap=str(sum(gaps)),mean_gap=str(sum(gaps)/len(gaps)) if gaps else '',
          max_gap=str(max(gaps)) if gaps else '',transitions=total('steps'),generated=total('generated'),
          peak_live=top('peak'),max_transitions=top('steps'),peak_retained=top('retained'),
          bands=total('bands'),gram_dots=total('gram'),charges=total('charges'),tax_terms=total('support_terms'),
          tax_calls=total('support_calls'),tax_dp=total('support_dp'),projection_terms=total('proj_ops'),
          edges_scanned=total('edge_visits'),forced=total('forced'),splits=total('splits'),
          cap_events=total('failed_cap'),median_cpu_ns=median(cpu),max_cpu_ns=max(cpu),
          cpu_ns=sum(cpu),wall_ns=total('wall_ns'),process_peak_kib=top('rss_kib')))
    for (dataset,geo,method) in dict.fromkeys((r['dataset'],r['geometry'],r['method']) for r in out):
        matches=[r for r in out if (r['dataset'],r['geometry'],r['method'])==(dataset,geo,method)]
        mats.append(dict(dataset=dataset,geometry=geo,method=method,
                         **{str(r['B']):r['accepted'] for r in matches}))
    report=dict(total=allstats,deterministic_sha256=digests,
                incumbent_regressions=len(bad),lost_acceptances=sum(r['lost_pass'] for r in bad))
    return {'ablation.csv':csvdata(out),'matrix.csv':csvdata(mats),'six-analysis.csv':csvdata(list(analyses.values())),
            'nesting.csv':csvdata(bad),'measurements.json':json.dumps(report,sort_keys=True,indent=2)+'\n'}
if __name__=='__main__':
    for file,text in run().items():
        with open(file,'x') as f:f.write(text)

