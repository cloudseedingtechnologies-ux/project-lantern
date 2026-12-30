"""Optional observational single-worker CPU measurement. Compare valid preselected rows."""
import csv,runpy,json,sys,zlib,platform
from pathlib import Path
from time import process_time_ns as timer
P=runpy.run_path(str(Path(__file__).with_name('panel.py')))
W=P['wire'];S=P['second'];O=P['oracle'];Q=P['Q'];need=P['need']
def seal(b):
    ret=[]
    for q in Q:
        d=O['decide'](b,q)
        ret.append((d['verdict'],tuple(int(x,16)for x in d['words'].split())if d['words']else None))
    return ret
def check(b,rows):
    gr=S['groups'](b)
    return [S['check'](gr,q,r)for q,r in zip(Q,rows)]
def go(out):
    out.mkdir()
    records=[]
    for ix,(study,tag,name,u,b,rows) in enumerate(P['join']()):
        times=dict(study=study,panel=tag,name=name,raw=u)
        start=timer(); rr=seal(b);times['seal']=timer()-start
        need(rr==rows,'wrong seal')
        start=timer(); vv=check(b,rr); times['secondary']=timer()-start
        need(vv==[r[0] for r in rows],'wrong check')
        def pack(mode):
            if mode==3:return W['encode'](rows,u)
            a=W['dense'](rows) if mode<2 else W['W']['pack'](rows)
            return W['frame'](mode,zlib.compress(a,9) if mode in (1,4) else a,u)
        for r in range(5):
            for j in range(5):
                mode=(ix+j+r)%5
                start=timer(); pkt=pack(mode);ts=timer()
                outrows=W['admit'](pkt,u,rr);stop=timer()
                a=['dense','dense_zlib','fixed60','adaptive','fixed_zlib'][mode]
                times[a+'_enc'+str(r)]=ts-start
                times[a+'_dec'+str(r)]=stop-ts
        records.append(times)
    def quant(seq):
        a=sorted(seq)
        return [a[(p*len(a)+99)//100-1] for p in (50,95)]
    res=dict(platform=platform.platform(),python=sys.version,zlib=zlib.ZLIB_RUNTIME_VERSION,unit='process ns per 32-slot frame, p50 and p95, nearest ranks',frames=len(records))
    for k in ['seal','secondary']:
        res[k]=quant([t[k]for t in records])
    for a in ('dense','dense_zlib','fixed60','adaptive','fixed_zlib'):
        for f in ('enc','dec'):
            k=a+'_'+f
            res[k]=quant([t[k+str(r)]for r in range(5)for t in records])
    with (out/'timings.csv').open('x')as f:
        w=csv.DictWriter(f,records[0].keys());w.writeheader();w.writerows(records)
    (out/'summary.json').write_text(json.dumps(res,indent=2)+'\n')
    print(json.dumps(res))
if __name__=='__main__':go(Path(sys.argv[1]))
