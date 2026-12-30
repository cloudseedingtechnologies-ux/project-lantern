"""No parameter changes after the final challenge. Full proof and result reconciliation."""
from pathlib import Path
import sys,os,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from factor_test import ROOT,E,O,need,R,Counter,read,streams,fresh,F
from final_panel import panel
import dictionary as D
def review(dest,check=True):
    archived=read('factor64/rows.json')
    saved=read('aggregate/proofs.json')+read('axis/extra_proofs.json')+read('sparse64/width_proofs.json')+read('factor64/proofs.json')
    items=list(streams())+[(f'groups{k}',w,rs,q) for k,w,rs,q in fresh()]+[(f'final{k}',w,rs,q) for k,w,rs,q in panel()]
    refs=iter(json.loads((dest/'proofs.json').read_bytes())) if check else None
    output=[];cost=[];inputs=[];proofs=[];bad=Counter()
    poly=R.coeffs(ROOT/'sources');basis=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    for i,(name,w,rs,qs) in enumerate(items):
        st,meta=R.seal(rs,poly)
        g,v=F.exact(rs,st);plan=D.seal(rs,st)
        previous=F.seal(rs,st)
        width=len(D.choose(st,g,v))
        need((width<=64)==(plan!=b'\x00'),'wrong budget')
        if plan[0]==4:
            for x in (plan+b'\x00',plan[:-1],b'\x04\x00',b'\x04\x01\x00',b'\x04\x01\x01\x00\x00'):
                try:D.decode(st,x)
                except ValueError:bad['invalid packet']+=1
                else:raise ValueError('bad dictionary accepted')
            try:D.verify(rs,st,plan[:-1]+bytes([plan[-1]^1]))
            except ValueError:bad['changed packet']+=1
            else:raise ValueError('invalid declaration')
        group='controls' if i<34 else 'width' if i<46 else 'directions' if i<58 else 'final'
        ref=saved[i] if i<len(saved) else next(refs) if refs is not None else None
        answers,witness=R.ask(st,meta,qs,ref)
        if i>=len(saved):proofs.append(witness);inputs.append(dict(name=name,w=w,rows=rs,qs=qs))
        cost.append(dict(group=group,name=name,width=w,required=width,packet=plan.hex(),prior_required=len(F.best(st,g,v)),
             seal=R.phash(['mean-dict-v1',meta['seal'],plan.hex()])))
        dense=O.densify([x[:3] for x in rs],'initial')
        values=[(*row[:4],t[3]) for row,t in zip(dense,rs,strict=True)]
        for t,q in zip(answers,qs,strict=True):
            priorrole,prior=F.deliver(st,q,t,previous)
            role,h=D.answer(st,q,t,plan)
            if prior:need(h==prior,'regression')
            if group!='final':need(prior==archived[len(output)]['words'] and list(q[0])==archived[len(output)]['key'],'shifted sample')
            raw,old=O.problem(values,(*q[0][3:],q[1],q[2]),basis)
            b=O.summed(raw)
            before=O.judge(b,old)
            reference=E.attention(st,q,[list(x[2]) for x in sorted(rs,key=lambda t:(t[2],t[0],t[1],t[3]))])
            mean=R.payload(E.exact_round(reference))
            need(O.judge(b,mean)['upper_ppq']*200<=10**15 and t['old_hex']==old,'uncapped mean')
            result=O.judge(b,h) if h else None
            if h:
                need(result['status']=='PASS' and (h==old)==(before['status']=='PASS'),'false acceptance or changed correct')
                if h!=old:need(result['upper_ppq']*200<=10**15 and h==mean,'quality')
            output.append(dict(group=group,label=name,width=w,key=q[0],cost=width,old=old,original=before,
                earlier=priorrole,prior=prior,method=role,answer=h,judgment=result,uncapped_mean=mean))
    need(len(output)==142 and (not check or next(refs,None) is None),'count')
    result={}
    for k in ('controls','width','directions','final'):
        t=[d for d in output if d['group']==k]
        result[k]=dict(n=len(t),previous=dict(Counter(d['earlier'] for d in t)),latest=dict(Counter(d['method'] for d in t)),
            uncapped_answers=len(t),cost_range=[min(d['cost'] for d in t),max(d['cost'] for d in t)],
            max_changed_ppq=max((d['judgment']['upper_ppq'] for d in t if d['method']=='replaced'),default=None),
            lost_correct=sum(d['original']['status']=='PASS' and d['answer']!=d['old'] for d in t))
    result['bad']=dict(bad)
    if not check:dest.mkdir(mode=0o700)
    for k,v in {'summary':result,'rows':output,'costs':cost,'inputs':inputs,'proofs':proofs}.items():
        file=dest/(k+'.json')
        if check:need(R.canonical(v)==R.canonical(json.loads(file.read_bytes())),'drift')
        else:R.dump(file,v)
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)==1:review(ROOT/'limits/final64')
    elif len(sys.argv)==3 and sys.argv[1]=='--propose':review(Path(sys.argv[2]),False)
    else:raise SystemExit('final_test.py [--propose FRESH_OUTPUT]')
