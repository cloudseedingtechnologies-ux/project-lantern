"""Check the 384 source rows of the results ledger from pinned physical inputs.
The external parent archive is unnecessary for this check. Runs no Desktop code.
"""
import csv,sys,json,hashlib,lzma,subprocess
from pathlib import Path
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import referee as R,fold
def ok(b,why):
    if not b:raise ArithmeticError(why)
def main():
    root=K/'sample'
    manifest=(root/'source.manifest').read_bytes()
    ok(R.sha(manifest)=='f7d704e7012d30964d9cf932acf9c32a7cdf6be510905c29c5792e13057a3724','manifest')
    for t in manifest.decode().splitlines():
        h,p=t.split('  ',1)
        if p.startswith('records/fbreakwater/') or p in ('controls/panel15.csv','controls/pairs15.out'):
            ok((root/p).is_file() and R.sha((root/p).read_bytes())==h,p)
    fold.audit_bank()
    records=root/'records/fbreakwater'
    streams=[json.loads(l) for l in (records/'streams.jsonl').read_text().splitlines()]
    wires=lzma.decompress((records/'wires.xz').read_bytes())
    lookup={}
    for i,t in enumerate(streams):
        raw=wires[i*20480:(i+1)*20480]
        ok(R.sha(raw)==t['raw'],t['id'])
        lookup[t['id']]=R.unpack(raw),fold.prepare(raw)[0]
    def rows(path):return csv.DictReader(open(K/path))
    seq=zip(rows('sample/controls/panel15.csv'),rows('original/requests.csv'),rows('compatibility/original.csv'),strict=True)
    counters=R.Counter()
    for x,y,z in seq:
        key=x['id'],x['index']
        ok(all(x[k]==y[k]==z[k] for k in ('id','wire','a','b','index')),key)
        r,p=lookup[x['id']]
        a,b=int(x['a']),int(x['b'])
        (v,n,*_),d,N=R.compute(r,a,b)
        ok(v==x['truth']==y['truth'] and n==x['nearest']==y['nearest'],key)
        decision='YES' if v=='POSSIBLE' else 'IMPOSSIBLE'
        ok(y['Compass_y']==z['y']==decision and int(y['Compass_risk'])==0 and y['Compass_words']==(n if decision=='YES' else ''),key)
        counters[decision]+=1
        if p:
            res=fold.ask(p,a,b)
            ok(res['y']==decision and res['words']==y['Compass_words'] and res['cost']==int(y['Compass_v']) and not res['risk'],key)
            counters['fold']+=1
        if x['harbor_y']=='YES':
            ok(z['words']==x['harbor_w'] and decision=='YES',key)
            counters['kept']+=1
            if y['Compass_words']!=z['words']:counters['changes']+=1
            if x['harbor_cert']=='1':
                ok(x['harbor_w']==n,key);counters['proved_prior']+=1
        elif x['harbor_y']=='HOLD':counters['held_to_'+decision]+=1
        else:ok(decision=='IMPOSSIBLE',key)
        if decision=='YES':
            for text in {z['words'],y['Compass_words']}:
                ok(R.certify(d,N,[int(s,16) for s in text.split()])[0]=='POSSIBLE',key)
    ok(counters==dict(YES=313,IMPOSSIBLE=71,fold=128,kept=289,changes=61,proved_prior=224,held_to_YES=24,held_to_IMPOSSIBLE=36),counters)
    data=subprocess.check_output([sys.executable,'-IBS',str(K/'sweep/contrasts.py'),str(root),str(K/'referee.py'),str(K/'sweep/results')])
    ok(data==(K/'sweep/results/contrasts.json').read_bytes(),'adjacent pair')
    print(json.dumps(dict(check='PASS',counts=counters),sort_keys=True))
if __name__=='__main__':main()
