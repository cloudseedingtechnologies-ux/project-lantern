"""Deterministic Compass study. Requires the pinned Desktop source tree."""
import sys,hashlib,lzma,csv,json,runpy
from collections import Counter
from pathlib import Path
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import compass as C
import referee as R
from compass import enforce as ok,sha
M=('Compass','Fold','Harbor','Ripple','Shore','Horner')
def src(root):
    return root/'breakwater_blind/deliver/generate.py'
def verify(root):
    for f in (K/'lock.sha256').read_text().splitlines():
        digest,name=f.split()
        ok(sha((src(root) if name=='generate.py' else K/name).read_bytes())==digest)
def archived(root):
    r=root/'records/fbreakwater'
    bank=lzma.decompress((r/'wires.xz').read_bytes())
    led=[json.loads(z) for z in lzma.open(r/'ledger.jsonl.xz')]
    for j,l in enumerate((r/'streams.jsonl').read_text().splitlines()):
        h=json.loads(l);w=bank[20480*j:20480*j+20480]
        ok(sha(w)==h['raw'])
        yield h['id'],h['family'],w,[tuple(t['q']) for t in led[16*j:16*j+16]]
def shift(w,qs):
    # First feasible move at a singleton site orthogonal to a scheduled query.
    rows=R.unpack(w)
    counts=Counter(t[:2] for t in rows)
    axis=min(range(2),key=lambda j:len({r[j] for r in rows}))
    vals={t[axis] for t in rows}
    for ix,(a,b) in enumerate(qs):
        for j,(x,y,*_) in enumerate(rows):
            if counts[x,y]!=1:continue
            for s in (1,-1):
                u,v=x+s*b,y-s*a
                if max(abs(u),abs(v))>128 or (u,v)[axis] in vals:continue
                old=int.from_bytes(w[7*j:7*j+7],'little')
                new=(old&~((1<<18)-1))|(u+128)|((v+128)<<9)
                raw=w[:7*j]+new.to_bytes(7,'little')+w[7*j+7:]
                ok(a*x+b*y==a*u+b*v and R.grouped(rows,a,b)==R.grouped(R.unpack(raw),a,b))
                return raw,dict(index=ix+1,row=j,old=[x,y],new=[u,v],original=sha(w))
    raise ValueError('no move')
def save(p,a):p.write_text(json.dumps(a,sort_keys=True,indent=2)+'\n')
def table(p,ls):
    with p.open('x',newline='') as f:
        d=csv.DictWriter(f,fieldnames=list(ls[0]),lineterminator='\n')
        d.writeheader();d.writerows(ls)
def challenge(root,panel):
    if panel=='original':yield from ((i,f,w,q,{}) for i,f,w,q in archived(root));return
    ok(panel in ('seeded','shear'))
    seed=bytes.fromhex((K/'seed.txt').read_text().strip())
    past={json.loads(l)['raw'] for p in (root/'records').glob('f*/streams.jsonl') for l in p.read_text().splitlines()}
    ok(len(past)==399)
    for i,f,w,q in runpy.run_path(str(src(root)))['cases'](seed):
        ok(sha(w) not in past)
        change={}
        if panel=='shear':
            if f not in ('shelf','shoal'):continue
            w,change=shift(w,q)
        ok(sha(w) not in past and len(q)==len(set(q))==16)
        yield i,f,w,q,change
def run(root,out,panel,methods=M):
    verify(root);C.configure(root)
    C.fold.audit_bank()
    out.mkdir()
    proof={};rows=[];prep={};stats={};old={}
    if panel=='original':
        old={(r['id'],int(r['index'])):r for r in csv.DictReader(open(root/'controls/panel15.csv'))}
    for i,f,w,qs,move in challenge(root,panel):
        print(panel,i,f,flush=True)
        raw=R.unpack(w)
        entries=[dict(id=i,family=f,wire=sha(w),index=idx,a=q[0],b=q[1],protected=int(idx==move.get('index'))) for idx,q in enumerate(qs,1)]
        prep[i]=dict(move=move)
        proof[i]=[]
        for method in methods:
            p,d=C.prepare(w,method)
            start={'Ripple':33251,'Horner':91033}.get(method,39159)
            ok(d['wire']==sha(w) and len(C.getbytes(p))<=15872)
            init={'version':1,'policy':method,'H':16,**d,'startup':start}
            prep[i][method]=init
            for row,(a,b) in zip(entries,qs):
                t=C.query(p,a,b,method)
                ok(t['v']<=24576 and t['mul']<=511 and t['width']<=1023 and t['visits']<=15 and t['attempts']<=10)
                ok(t['y'] in ('YES','IMPOSSIBLE','HOLD') and len(t['words'].split())==(4 if t['y']=='YES' else 0))
                if old and method.lower()+'_y' in old[i,row['index']]:
                    z=old[i,row['index']];ok(z['wire']==row['wire'] and (int(z['a']),int(z['b']))==(a,b))
                    for src1,dst in [('y','y'),('words','w'),('risk','risk'),('v','v')]:
                        if str(t[src1])!=z[method.lower()+'_'+dst]:raise ValueError((i,row['index'],method,src1,t[src1],z[method.lower()+'_'+dst]))
                row.update({method+'_'+k:v for k,v in t.items()})
        for row in entries:
            (truth,words,lo,hi,prec),d,N=R.compute(raw,row['a'],row['b'])
            row.update(truth=truth,nearest=words)
            proof[i].append([row['index'],truth,words,lo,hi,prec])
            for method in methods:
                v=lambda k:row[method+'_'+k]
                if v('y')=='YES':
                    ok(truth=='POSSIBLE' and R.certify(d,N,[int(z,16) for z in v('words').split()])[0]=='POSSIBLE')
                    mismatch=sum(1<<j for j,(k,l) in enumerate(zip(v('words').split(),words.split())) if k!=l)
                    ok(not mismatch&~v('risk'))
                if v('y')=='IMPOSSIBLE':ok(truth=='IMPOSSIBLE')
        rows+=entries
    ok(len(set(r['wire'] for r in rows))*16==len(rows))
    for m in methods:
        def col(f):return [r[m+'_'+f] for r in rows]
        setup,init,reads=[sum(g[m][k] for g in prep.values()) for k in ['setup','startup','reads']]
        stats[m]=dict(yes=col('y').count('YES'),impossible=col('y').count('IMPOSSIBLE'),hold=col('y').count('HOLD'),
           signed=sum(y=='YES' and not z for y,z in zip(col('y'),col('risk'))),
           nearest=sum(r[m+'_words']==r['nearest'] for r in rows),
           setup=setup,init=init,query=sum(col('v')),total=setup+init+sum(col('v')),
           setup_bytes=reads,query_bytes=sum(col('reads')),read=reads+sum(col('reads')),
           maxima={k:max(col(k)) for k in ['v','reads','width','mul','visits','attempts']},
           routes=dict(Counter(x[m]['route'] for x in prep.values())))
        if 'Compass' in methods:
            comp=Counter()
            for r in rows:
                y=r[m+'_y'];cy=r['Compass_y']
                if y=='YES' and cy=='YES':
                    comp['changed' if r[m+'_words']!=r['Compass_words'] else 'kept']+=1
                if y=='YES' and cy!='YES':comp['lost']+=1
                if y=='IMPOSSIBLE' and cy!='IMPOSSIBLE':comp['lost_exclusion']+=1
                if y=='HOLD':comp['to_'+cy]+=1
                if y=='YES' and not r[m+'_risk'] and (cy!='YES' or r['Compass_risk']):comp['lost_proof']+=1
            stats[m]['transition_to_Compass']=dict(comp)
    save(out/'prep.json',prep);save(out/'oracle.json',proof)
    table(out/'requests.csv',rows)
    save(out/'summary.json',dict(rows=len(rows),truth=Counter(x['truth'] for x in rows),results=stats))
    print('PASS',panel,len(rows))
if __name__=='__main__':
    root,out,panel=sys.argv[1:4]; run(Path(root).resolve(),Path(out),panel,sys.argv[4:] or M)

