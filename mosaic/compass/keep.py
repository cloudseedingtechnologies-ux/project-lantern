"""Retrospective compatibility control, designed after both panels.
Keep Shore except on admitted Fold packets with an invariant value profile.
"""
import csv,sys,json
from pathlib import Path
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import study as s
C=s.C
def prepare(raw):
    base,b=C.prepare(raw,'Shore')
    m=C.fold.Meter(1024)
    charges=0;reads=b['reads']
    state=base;route='Shore'
    if m('Eq',base.state.light,4) and m('Eq',base.state.n,1024):
        packet,u=C.fold.prepare(raw);charges+=u['setup'];reads+=u['raw_bytes']
        if packet:
            ids=packet[14:34]
            shared=[[m('Eq',ids[j],ids[j+5*t]) for t in (1,2,3)]for j in range(1,5)]
            if any(all(g) for g in shared):state=packet;route='Fold'
    return state,dict(wire=b['wire'],packet=s.sha(C.getbytes(state)),setup=b['setup']+charges+m.cost,
                      reads=reads,start=39159,route=route,tests=m.cost)
def run(root,out):
    C.configure(root)
    out.mkdir();results={}
    for panel in ('original','seeded'):
        data=list(csv.DictReader(open(K/panel/'requests.csv')))
        rows=[];prep={}
        for i,f,w,Q,_ in s.challenge(root,panel):
            state,bill=prepare(w);prep[i]=bill
            for k,(a,b) in enumerate(Q,1):
                answer=C.query(state,a,b,'Shore')
                r=data[len(rows)]
                s.ok((r['wire'],r['id'],int(r['index']),int(r['a']),int(r['b']))==(bill['wire'],i,k,a,b))
                engine='Shore' if bill['route']=='Shore' else 'Fold'
                for field in answer:s.ok(str(answer[field])==r[engine+'_'+field])
                if r['Harbor_y']=='YES':
                    s.ok(answer['y']=='YES' and r['Harbor_words']==answer['words'])
                    if int(r['Harbor_risk'])==0:s.ok(not answer['risk'])
                else:
                    s.ok(answer['y']==('YES' if r['truth']=='POSSIBLE' else 'IMPOSSIBLE'))
                    if answer['y']=='YES':s.ok(answer['words']==r['nearest'] and not answer['risk'])
                rows.append(dict(id=i,wire=bill['wire'],index=k,a=a,b=b,**answer))
        st=sum(t['setup']for t in prep.values())
        q=sum(t['v']for t in rows)
        results[panel]=dict(answers=s.Counter(r['y'] for r in rows),kept=sum(r['Harbor_y']=='YES' for r in data),
            proved=sum(r['y']=='YES' and not r['risk']for r in rows),total=st+q+39159*len(prep),query=q,setup=st,
            init=39159*len(prep),reads=sum(t['reads']for t in prep.values())+sum(t['reads'] for t in rows),
            peak=max(r['v']for r in rows))
        s.table(out/(panel+'.csv'),rows);s.save(out/(panel+'.json'),prep)
    s.save(out/'summary.json',results)
    print(results)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
