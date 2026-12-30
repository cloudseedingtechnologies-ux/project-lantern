"""Final side-record assessment. Never route based on a score or reference label."""
import os,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import factor as F
from sparse_trial import ROOT,need,R,E,O,Counter,streams
from groups import fresh

def read(k):return json.loads((ROOT/'limits'/k).read_bytes())
def run(out,replay=True):
    p=R.coeffs(ROOT/'sources')
    poly=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    base=read('sparse64/rows.json')+read('sparse64/width.json')
    history=read('aggregate/proofs.json')+read('axis/extra_proofs.json')+read('sparse64/width_proofs.json')
    examples=list(streams())+[(f'groups{k}',w,rs,qs) for k,w,rs,qs in fresh()]
    stored=iter(json.loads((out/'proofs.json').read_bytes())) if replay else None
    trials=[];witness=[];panels=[];extras=[];seen=0;negative=Counter()
    for i,(name,w,rs,qs) in enumerate(examples):
        st,meta=R.seal(rs,p)
        q=F.seal(rs,st);prev=F.S.seal(rs,st)
        keys,values=F.exact(rs,st)
        needed=len(F.best(st,keys,values));oldwidth=len(F.S.seal(rs,st,True))
        need(needed<=oldwidth and ((needed<=64)==(q!=b'\x00')),'length')
        if q[0]==3:
            for bad in (q+b'\x00',q[:-1],b'\x03\x80',b'\x03\x01\x01\x00\x01',q[:-1]+bytes([q[-1]^3])):
                try:F.verify(rs,st,bad)
                except ValueError:negative['preparation binding']+=1
                else:raise ValueError('unbound')
            for bad in (q+b'\x00',q[:-1],b'\x03\x80',b'\x03\x01\x01\x00\x01'):
                try:F.decode(st,bad)
                except ValueError:negative['malformed']+=1
                else:raise ValueError('bad frame accepted')
        ref=history[i] if i<len(history) else next(stored) if replay else None
        ans,t=R.ask(st,meta,qs,ref)
        if i>=len(history):witness.append(t);extras.append(dict(name=name,width=w,rs=rs,qs=qs))
        vs=O.densify([t[:3] for t in rs],'initial')
        block=[(*v[:4],t[3]) for t,v in zip(rs,vs,strict=True)]
        group='controls' if i<34 else 'width' if i<len(history) else 'new'
        panels.append(dict(group=group,name=name,w=w,needed=needed,sparse=oldwidth,
            packet=q.hex(),extended_seal=R.phash(['factor64',meta['seal'],q.hex()])))
        for r,question in zip(ans,qs,strict=True):
            method,h=F.deliver(st,question,r,q)
            prior,h0=F.S.answer(st,question,r,prev)
            if h0 is not None:need(h0==h,'lost sparse success')
            if group!='new':
                need(base[seen]['words']==h0 and base[seen]['key']==list(question[0]),'prior mismatch');seen+=1
            stuff,initial=O.problem(block,(*question[0][3:],question[1],question[2]),poly)
            need(initial==r['old_hex'],'prior words')
            truth=O.summed(stuff);orig=O.judge(truth,initial);status=O.judge(truth,h) if h else None
            # An uncapped direct calculation supplies a delivery comparison on all inputs.
            ordered=[list(t[2]) for t in sorted(rs,key=lambda t:(t[2],t[0],t[1],t[3]))]
            box=E.attention(st,question,ordered);best=E.exact_round(box)
            need(best is not None and E.grade(box,best,200)=='PASS','direct reference')
            best_words=R.payload(best)
            need(O.judge(truth,best_words)['upper_ppq']*200<=10**15,'direct oracle')
            if h is not None:
                need(status['status']=='PASS' and ((h==initial)==(orig['status']=='PASS')),'wrong outcome')
                if h!=initial:need(h==best_words and status['upper_ppq']*200<=10**15,'rounded words')
            trials.append(dict(group=group,name=name,w=w,key=question[0],initial=initial,classification=orig,base=r['method'],
                           sparse=prior,method=method,words=h,score=status,uncapped_mean=best_words,bytes=needed))
    need(seen==len(base)==70 and (not replay or next(stored,None) is None),'identity')
    report={}
    for group in ('controls','width','new'):
        a=[z for z in trials if z['group']==group]
        report[group]=dict(total=len(a),base=dict(Counter(z['base'] for z in a)),sparse=dict(Counter(z['sparse'] for z in a)),
                factor=dict(Counter(z['method'] for z in a)),uncapped_means=len(a),
                required=[min(z['bytes'] for z in a),max(z['bytes'] for z in a)],
                max_corrected_ppq=max((z['score']['upper_ppq'] for z in a if z['method']=='replaced'),default=None),
                lost_correct=sum(z['classification']['status']=='PASS' and z['words']!=z['initial'] for z in a))
    report['negative']=dict(negative)
    if not replay:out.mkdir(mode=0o700)
    for k,v in {'summary':report,'rows':trials,'proofs':witness,'packets':panels,'inputs':extras}.items():
        path=out/(k+'.json')
        if replay:need(R.canonical(v)==R.canonical(json.loads(path.read_bytes())),'drift')
        else:R.dump(path,v)
    print(json.dumps(report,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)==1:run(ROOT/'limits/factor64')
    elif len(sys.argv)==3 and sys.argv[1]=='--propose':run(Path(sys.argv[2]),False)
    else:raise SystemExit('factor_test.py [--propose FRESH_OUTPUT]')
