"""Retain all strict negatives. Re-evaluate the 34 controls and 36 width queries."""
import sys,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sparse as S
from anchor_trial import O,R,ROOT,need,controls,opposite,Counter,E
from width import make
def streams():
    for name,amp,rs in [*controls(),*opposite()]:
        yield name,amp,rs,[(('fixture',name,len(rs),0,1,0),(1,0,0),(0,)*61)]
    for k,w,rs,qs in make():yield 'width'+str(k),w,rs,qs

def run(out,check=True):
    base=json.loads((ROOT/'limits/axis/report.json').read_bytes())['records']
    previous=json.loads((ROOT/'limits/aggregate/proofs.json').read_bytes())+json.loads((ROOT/'limits/axis/extra_proofs.json').read_bytes())
    fresh=iter(json.loads((out/'width_proofs.json').read_bytes())) if check else None
    records=[];proofs=[];decl=[];negative=Counter();panel=[];inputs=[]
    poly=R.coeffs(ROOT/'sources')
    pg=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    for j,(name,a,rs,qs) in enumerate(streams()):
        st,meta=R.seal(rs,poly)
        packet=S.seal(rs,st)
        size=len(S.seal(rs,st,True))
        need((packet!=b'\x00')==(size<=64),'budget')
        decl.append(dict(name=name,a=a,required=size,packet=packet.hex(),seal=R.phash(['sparse64',meta['seal'],packet.hex()])))
        if packet!=b'\x00':
            bogus=packet[:-1]+bytes([packet[-1]^1])
            try:S.verify(rs,st,bogus)
            except ValueError:negative['altered sparse packet']+=1
            else:raise ValueError('unbound alteration')
        for bad in (b'\x00\x00',b'\x00'*65,b'\x02\x80',b'\x01\x00\x01',b'\x01\x81\x00\x03'):
            try:S.decode(st,bad)
            except ValueError:negative['invalid record']+=1
            else:raise ValueError('malformed bytes')
        ref=previous[j] if j<len(previous) else next(fresh) if check else None
        ans,w=R.ask(st,meta,qs,ref)
        if j>=len(previous):
            inputs.append(dict(name=name,width=a,rs=rs,qs=qs));proofs.append(w)
        vs=O.densify([x[:3] for x in rs],'initial')
        group=[(*x[:4],t[3]) for x,t in zip(vs,rs,strict=True)]
        for prev,q in zip(ans,qs,strict=True):
            how,word=S.answer(st,q,prev,packet)
            raw,old=O.problem(group,(*q[0][3:],q[1],q[2]),pg)
            need(prev['old_hex']==old,'D64')
            true=O.summed(raw)
            first=O.judge(true,old);final=O.judge(true,word) if word else None
            if word:
                need(final['status']=='PASS' and (old==word)==(first['status']=='PASS'),'unexpected accuracy change')
                if word!=old:need(final['upper_ppq']*200<=10**15,'quality')
            if prev['hex'] is not None:need(prev['hex']==word,'new refusal')
            row=dict(name=name,arg=a,key=q[0],p=prev['method'],original=old,first=first,how=how,
                     words=word,final=final,packet=packet.hex(),required=size)
            if j<len(base):
                need(base[j]['name']==name and base[j]['amp']==a and base[j]['old']==old,'control order')
                if base[j]['decoded_words'] is not None:
                    need(base[j]['decoded_words']==word,'earlier success lost')
                records.append(row)
            else:panel.append(row)
    need(not check or next(fresh,None) is None,'trailing')
    need(len(records)==34 and len(panel)==36,'sets')
    cases={}
    for k in (1,2,4,8):
        sub=[q for q in panel if q['arg']==k]
        cases[str(k)]=dict(required=[q['required'] for q in sub[::3]],initial=dict(Counter(t['p'] for t in sub)),
                    after=dict(Counter(t['how'] for t in sub)))
    result=dict(controls=dict(Counter(x['how'] for x in records)),
        controls_bytes=[min(x['required'] for x in records),max(x['required'] for x in records)],
        max_replacement_error_ppq=max(t['final']['upper_ppq'] for t in [*records,*panel] if t['how']=='replaced'),
        width=cases,negative=dict(negative))
    if not check:out.mkdir(mode=0o700)
    for k,v in {'receipt':result,'rows':records,'width':panel,'packets':decl,'width_proofs':proofs,'width_inputs':inputs}.items():
        file=out/(k+'.json')
        if check:need(R.canonical(v)==R.canonical(json.loads(file.read_bytes())),'drift')
        else:R.dump(file,v)
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)==1:run(ROOT/'limits/sparse64')
    elif len(sys.argv)==3 and sys.argv[1]=='--propose':run(Path(sys.argv[2]),False)
    else:raise SystemExit('sparse_trial.py [--propose FRESH_OUTPUT]')
