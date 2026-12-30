"""Offline command map. All outputs target fresh relative paths in a private scratch copy."""
from pathlib import Path
CASES={}
def add(k,py,audit=None):
    target='work/'+k
    CASES[k]=[py+' '+target]
    if audit:
        CASES[k].append(audit+' '+target+' tmp/'+k+'.json')
for k,tag in [('development','dev'),('prospective','blind')]:
    add(k,'study/freeze.py '+tag)
    for p,t in [('trace','traces'),('seal','seals')]:
        CASES[k].append('study/'+p+'_audit.py work/'+k+' tmp/'+k+'-'+t+'.json')
add('plane','plane/run.py run','plane/verify.py')
for t,k in [('dev','folddev'),('blind','oblique')]:
    add(k,'oblique/study.py '+t,'oblique/check.py '+t)
    add('atlas'+t,'oblique/atlas_run.py '+t)
for stem,runs,checker,panels in [
 ('stride','stride/trial.py','stride/verify_run.py','dev hard new'),
 ('weave','weave/run_all.py','weave/check_frame.py','dev hard new transfer'),
 ('ray','rays/trial_grid.py','rays/recheck.py','dev hard new transfer grid'),
 ('stamp','stamps/supplement.py','stamps/audit_repeat.py','grid repeat'),
 ('twin','lift/evaluate.py','lift/audit_twin.py','grid repeat confirm')]:
    for p in panels.split():add(stem+p,runs+' '+p,checker+' '+p)
for k,cmd in [('new','stride/atlas_bridge.py'),('transfer','weave/all544.py'),('grid','rays/atlas_grid.py'),
              ('repeat','stamps/atlas_repeat.py'),('confirm','lift/comparator.py')]:add('atlas'+k,cmd)
add('flex','flex/assess.py')
add('quartz','quartz/compare.py')
add('plus','plus/experiment.py')
add('band','band/sweep.py')
add('ridge','ridge/cases.py')
TIMES={
    'edgeclock':'reports/edge_time.py work work/edgeclock',
    'quartztime':'reports/quartz_timing.py work/quartz work/quartztime',
    'timing':'study/timing.py work/prospective work/timing',
    'bench':'reports/benchmark.py work work/bench',
    'timerepeat':'reports/twin_timing.py work work/timerepeat repeat',
    'timeconfirm':'reports/twin_timing.py work work/timeconfirm confirm'
}
SUPPORT=['upstream','controls','sample']
ORDER=('stamprepeat oblique folddev twinconfirm band plus ridge raygrid stridenew weavetransfer rayhard development weavehard '
       'stridehard prospective stampgrid raydev plane weavenew twinrepeat stridedev weavedev raytransfer raynew '
       'upstream twingrid controls quartz sample').split()
ORDER+=sorted(set(CASES)-set(ORDER))
if len(set(ORDER))!=len(ORDER)or set(ORDER)!=set(CASES)|set(SUPPORT):raise ValueError('order')
