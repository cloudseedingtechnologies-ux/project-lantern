"""Short prefix controls. No window predictor or old mask enters admission."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
from experiment import tick,old35
from follow import admission,eager
def main():
    out=[]
    for p in (1,2,3):
        b,g,h,v=panel(p);m,get=setup(b,g,h,True)
        op=3+(len(b)+127)//64;C=capacity(sum(map(len,m)))
        for n in traces.traces:
            a=list(traces.gen(p,n));full=list(range(len(a)))
            old=old35(a,op)
            regular=set(range(10433-32*op-1,len(a),65))
            old_lost=len(regular&old)
            baseline=tick(a,op,2,736)
            bad=[i for i in full if baseline[i][0]==baseline[i][1]]
            raw=[None]*len(a)
            def log(i,s,f,x):raw[i]=(s,f)
            route(iter(a),op,2,C,'immediate',log)
            r=admission(raw,a)
            ix=next((i for i in full if i not in r),None)
            places={len(a)-1}
            if ix is not None:places.update(i for i in (ix-1,ix,ix+1,ix+29,ix+131)if i<len(a))
            for j in sorted(places):
                ev=a[:j+1];signals=[None]*len(ev)
                def observe(i,s,f,x):
                    need(signals[i] is None and x==ev[i][1],'address')
                    if f!=s:need(ev[i][0]<s<f<=ev[i][0]+2048,'deadline')
                    signals[i]=(s,f)
                st=eager(ev,op,2,C,'terminal',observe)
                protected=admission(raw[:j+1],ev)
                issued=admission(signals,ev)
                need(all(raw[k]==signals[k]for k in protected),'previous clock')
                extra=issued-protected
                need(len(extra)==st['terminal'],'one')
                for k in extra:need(get(m,ev[k][1])==v[ev[k][1]],'signed')
                out.append(dict(panel=p,trace=n,stop=j+1,first_overflow=bad[0]+1 if bad else '',
                    original_periodic_refusals=len(regular),misclassified_as_drops=old_lost,
                    missed_actual_drops=len(set(full)-regular-old),kept=len(protected),extra=len(extra),
                    extra_offer=next(iter(extra))+1 if extra else '',lost=len(protected-issued)))
    table('ends.csv',out)
    print('early endpoints',len(out),sum(x['extra']for x in out))
if __name__=='__main__':main()
