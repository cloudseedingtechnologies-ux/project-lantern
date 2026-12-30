"""Cross-check counts independently from committed depths on this particular trace."""
import json
from pathlib import Path
import sys

def check(x):
    if not x:
        raise RuntimeError("receipt discrepancy")

def check_history(rows):
    hist={}
    for r in rows:
        frame=r['frame']
        if r['visit']==1: hist[frame]=(4,4)
        high,last=hist[frame]
        demand=max([4]+[d*4-i for i,d in enumerate(r['report'][:4])])
        check(4<=demand<=8)
        check(r['report'][7]==12+demand)
        for arm,pf in [('pf4',4),('recent',last),('hint',high),('pf8',8),
                       ('header4',4),('header8',8),('adaptive',high)]:
            skip=4 if r['visit']>1 and arm in ('header4','header8','adaptive') else 0
            expected=[[skip,12+pf]]
            if demand>pf:
                expected.append([12+pf,12+demand])
            check(r['issued'][arm]==expected)
        hist[frame]=(max(demand,high),demand)

def main():
    prefix,rec=(json.loads(Path(p).read_bytes()) for p in sys.argv[1:])
    check(len(prefix)==486 and len(rec['queries'])==288 and len(rec['shock_queries'])==16)
    check_history(rec['queries'])
    check_history(rec['shock_queries'])
    print("Buffered replay only. Numbers are 4 KiB blocks / read calls.")
    for h in (1,3):
        print("Archive at 10 percent,",h,"head" if h==1 else "heads")
        for pf in (4,5,6,7,8):
            rows=[r for r in prefix if r['heads']==h and r['tau_pct']==10 and r['pf']==pf]
            print('pf%d'%pf,sum(r['blocks'] for r in rows),sum(r['calls'] for r in rows),sep='  ')
    print("Three heads. Nine sequences, including first visit.")
    print('visits'.ljust(9),*(k.ljust(9) for k in ['pf4','recent','hint','pf8','header4','adaptive','tail4','header8']))
    for n in (1,2,4,8,16,'spike'):
        d=rec['shock'] if n=='spike' else rec['summary'][f'3h_R{n}']
        print(str(n).ljust(9),*(('%s/%s'%(d[k]['blocks'],d[k]['calls'])).ljust(9) for k in
                              ['pf4','recent','hint','pf8','header4','adaptive','tail4','header8']))
    print('Spike is one constructed 16-visit sequence.')
    print('PASS independent interval checks and replay')
if __name__=='__main__':
    main()
