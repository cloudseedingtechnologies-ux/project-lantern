"""Regrade a fixed study. Uses receipts bound to the original 125 wires rather than recomputing truth."""
from pathlib import Path
from collections import Counter
from itertools import accumulate
import json,lzma,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from selector import BUDGET,admit,early,FEE,HIST,RAW,BANK,PROBE_FEE,GUARD
from collect import pinned,sha,need
def record(d0,x):
    d=dict(d0)
    d.update(prefix=x['prefix'],paths=x['paths'])
    cols=list(zip(*d['calls'],strict=True))
    d['sums']=[list(accumulate(col,initial=0))for col in cols]
    d['wake']=list(accumulate((int(i==2)for i in cols[5]),initial=0))
    d['num']=list(accumulate((int(i==1)for i in cols[5]),initial=0))
    need(all(i in (0,1)for i in cols[7]) and list(cols[7])==[int(i==1)for i in cols[5]],'signed Split')
    need(not d['eligible'] or not any(cols[10]),'Orbit signed nearest under eligibility')
    return d
def row(d,h=None,forecast=None,B=BUDGET):
    if h is None:h=d['H']
    if forecast is None:forecast=h
    j,m,p=d['J'],d['M'],d['P'];s=d['sums']
    t=d['seal']+s[3][h];z=t+s[6][h]
    br=d['reads']+s[4][h]
    ready=d['eligible'];want=admit(j,m,p,forecast,B)
    need(not want or ready,'reserve')
    if ready:
        o=FEE+BANK+s[8][h]
        obr=RAW+s[9][h]
    exact=ready and o<z
    sel=want and not exact; missed=exact and not want
    billed=want and o<t
    num=d['num'][h];nc=d['wake'][h];yes=s[2][h]
    selected=o if want else z+FEE
    traffic=obr if want else br+RAW
    extra=s[6][h]
    prep=(FEE+BANK if want else FEE+d['seal'])+HIST
    trigger=forecast>=512
    stop=trigger and early(*d['prefix'],forecast,B)
    need(not stop or not want,'safe early stop')
    change=GUARD+PROBE_FEE*trigger-(FEE+HIST)*stop
    reads=trigger*(6*512)-stop*RAW
    if B==BUDGET and forecast==h==d['H']:
        for k,adjustment,io,reject in (('simple',0,0,False),('prefix',change,reads,stop)):
            route,seal,read,_,e=d['paths'][k]
            need((route,seal,read,e)==('Orbit'if want else 'Split',prep+adjustment,RAW+(0 if want else d['reads'])+io,reject),k)
    return Counter(streams=1,calls=h,yes=yes,impossible=h-yes,eligible=ready,orbit=want,
        base=t,baseSign=z,switchStream=o if ready else t+FEE,switchSign=o if ready else z+FEE,
        rawSignDifferences=nc,rawNumericDifferences=num,
        rejectAliasSign=nc*(not want),numeric=num*(not want),sign=0,
        forecastRaw=selected+HIST-extra*(not want),forecast=selected+HIST,
        forecastPrep=prep,forecastQuery=selected+HIST-prep,assignedAddendum=extra*(not want),
        forecastEarly=selected+HIST+change,stops=stop,
        baseReads=br,forecastReads=traffic,forecastEarlyReads=traffic+reads,
        cheaperThanRaw=selected+HIST<t,cheaperThanSigned=selected+HIST<z,
        earlierCheaperThanSigned=selected+HIST+change<z,
        hypothetical=min(z,o)if ready else z,missedProjected=missed,unprofitable=sel,
        regretExcludingScreen=((o if want else z)-min(o,z) if ready else 0),
        earliestMeasuredSetup=change+prep,routeSigns=nc*want,forecastCalls=h*want,
        splitCheaper=selected+HIST>t)
def summary(inp,h=None,forecast=None,B=BUDGET):
    stats=Counter()
    for d in inp:stats.update(row(d,h,forecast,B))
    need(stats['forecastPrep']+stats['forecastQuery']==stats['forecast'],'sum')
    return dict(stats)
def small(x):
    return {k:x[k]for k in ('calls','baseSign','forecast','forecastEarly','hypothetical','regretExcludingScreen',
                              'orbit','missedProjected','unprofitable','numeric','cheaperThanSigned')}
def ordering(inps):
    compare=[]
    for name,d in sorted(inps.items()):
        if not d['eligible'] or d['H']!=544:continue
        v=sorted(d['calls'],key=lambda x:(abs(x[0])+abs(x[1]),x[0],x[1]))
        def signedGap(calls):
            y=d['seal']+sum(t[3]+t[6]for t in calls)
            o=FEE+BANK+sum(t[8]for t in calls)
            return dict(signed=y,orbital=o,gain=y-o,possible=sum(t[2]for t in calls))
        near=signedGap(v[:256]);far=signedGap(v[-256:])
        if near['gain']*far['gain']<0:
            compare.append(dict(name=name,raw=d['raw'],H=256,J=d['J'],M=d['M'],inner=near,outer=far,orbit=admit(d['J'],d['M'],d['P'],256)))
    return compare
def valid():
    d=pinned(D/'events.json.xz','30d1d90cccf10da622c7ff925a48de0e49bcc79c8919d1bfe47394433d30da6b')
    need(sha(lzma.decompress(d))=='fb9ed209e1dda7a18746c645fdb6b0994a02e3b5caba166b39e501408172653f','expanded')
    z=json.loads(lzma.decompress(d))
    x=json.loads((D/'dispatch.json').read_bytes())
    inp={g:record(v,x[g]) for g,v in z.items()}
    allv=list(inp.values())
    summary0=summary(allv)
    need((summary0['yes'],summary0['impossible'],summary0['base'],summary0['switchStream'],summary0['baseSign'])==(59381,2118,323628122,362730675,323897753),'baseline')
    long=[v for v in allv if v['H']==544]
    need(len(long)==113,'complete')
    report=dict(observed=summary0,fullLength=summary(long),ablation={k:small(summary(allv,B=k))for k in (0,32768,49152,57344,65536,73728,81920,98304,131072,262144)},
                prefixes={h:small(summary(long,h))for h in (1,32,64,128,192,256,320,384,448,480,512,544)},
                forecastError={'%s/%s'%(f,h):small(summary(long,h,f))for f,h in ((1,544),(64,544),(256,544),(384,544),(544,1),(544,64),(544,256),(544,384))},
                sameWireReversals=ordering(inp))
    return report
if __name__=='__main__':print(json.dumps(valid(),sort_keys=True,indent=2))
