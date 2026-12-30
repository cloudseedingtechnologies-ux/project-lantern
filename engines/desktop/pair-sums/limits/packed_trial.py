"""Audit an optional replacement for the 9-byte rule. Keep the original transcript intact."""
import os,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import data,aliases,snapshot,O,ROOT,R,need,Counter
import keysum as K
import endpoints as E
def controls():
    yield from data()
    for k in (7,8):
        name='split'+str(k)
        for amp in (13,16):
            rows=aliases(amp,k,True)
            # Same score at gain zero, distinct scalar keys.
            for i in range(-4,0):
                a,b,v,m=rows[i]
                rows[i]=(a,((1 if v[3]>0 else -1),)+(0,)*60,v,m)
            yield name,amp,rows

def run(out,check=True):
    poly=R.coeffs(ROOT/'sources')
    pg=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    old=json.loads((ROOT/'limits/evidence/report.json').read_bytes())['tests']
    test=[];recs=[];proofs=[];last={};attacks=Counter()
    witness=iter(json.loads((out/'proofs.json').read_bytes())) if check else None
    for j,(name,amp,rs) in enumerate(controls()):
        st,s=R.seal(rs,poly)
        snap=snapshot(st)
        record=K.seal(rs,st)
        q=(('fixture',name,len(rs),0,1,0),(1,0,0),(0,)*61)
        ans,tr=R.ask(st,s,[q],next(witness) if check else None)
        r=ans[0]
        how,w=K.fallback(st,q,r,record)
        if j<len(old):
            prev=old[j]
            need((prev['name'],prev['amplitude'],prev['original'])==(name,amp,r['old_hex']),'link')
            need(w is not None and (prev['delivered'] is None or prev['delivered']==w),'regression')
        else:
            need(how=='unsupported' and w is None and r['hex'] is None,'hard limit lost')
            if amp==13:last[name]=(snap,s,record,r,tr)
            else:need(last.pop(name)==(snap,s,record,r,tr),'different summaries')
        if record!=b'\x00':
            try:K.decode(st,record+b'\x00')
            except ValueError:attacks['extra_byte_rejected']+=1
            else:raise ValueError('invalid byte accepted')
            try:K.decode(st,b'\x00\x00')
            except ValueError:attacks['wrong_disabled_code']+=1
            else:raise ValueError('overlong zero')
        # A distinct verifier measures every delivered answer in the common domain.
        vs=O.densify([item[:3] for item in rs],'initial')
        group=[(*prior[:-1],v[-1]) for prior,v in zip(vs,rs,strict=True)]
        raw,old_words=O.problem(group,(0,1,0,q[1],q[2]),pg)
        truth=O.summed(raw);initial=O.judge(truth,old_words)
        need(old_words==r['old_hex'],'prior changed')
        final=O.judge(truth,w) if w is not None else None
        if w is not None:
            need(final['status']=='PASS' and (old_words==w)==(initial['status']=='PASS'),'delivered error')
            if w!=old_words:need(final['upper_ppq']*200<=10**15,'quality')
            if how=='replaced':
                need(K.box(K.decode(st,record),q)==E.attention(st,q,[list(row[2]) for row in
                     sorted(rs,key=lambda t:(t[2],t[0],t[1],t[3]))]),'wrong aggregate interval')
        else:need(initial['status']=='FAIL','accurate lost')
        recs.append(dict(name=name,amp=amp,rows=rs,key=q))
        test.append(dict(name=name,amplitude=amp,base=s['seal'],packet=record.hex(),bytes=len(record),
             extended=R.phash(['keysum-v1',s['seal'],record.hex()]),how=how,
             previous=r['hex'],original=r['old_hex'],words=w,reference=initial,final=final))
        proofs.append(tr)
    need(not last and (not check or next(witness,None) is None),'unbound data')
    size=dict(Counter(str(t['bytes']) for t in test))
    result=dict(experiments=test,tests=dict(attacks),base_20=dict(Counter(t['how'] for t in test[:20])),
        extra_4=dict(Counter(t['how'] for t in test[20:])),observed_width=size,theoretical_max=13,
        worst_changed_upper_ppq=max(t['final']['upper_ppq'] for t in test if t['how']=='replaced'))
    if not check:out.mkdir(mode=0o700)
    for k,v in {'report':result,'proofs':proofs,'inputs':recs}.items():
        file=out/(k+'.json')
        if not check:R.dump(file,v)
        else:need(R.canonical(v)==R.canonical(json.loads(file.read_bytes())),'drift')
    print(json.dumps({k:v for k,v in result.items() if k!='experiments'},sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)==1:run(ROOT/'limits/aggregate')
    elif len(sys.argv)==3 and sys.argv[1]=='--propose':run(Path(sys.argv[2]),False)
    else:raise SystemExit('packed_trial.py [--propose FRESH_OUTPUT]')
