"""Why a packet must be tied to source preparation rather than a summary alone."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit import A,O,R,need,ROOT,read,reject
from anchor_trial import opposite
from trial import snapshot

def run():
    traces=read('axis/extra_proofs.json')
    poly=R.coeffs(ROOT/'sources')
    grid=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    states={};records=[]
    for (name,sign,rs),ref in zip(opposite(),traces,strict=True):
        st,meta=R.seal(rs,poly)
        q=(('fixture',name,len(rs),0,1,0),(1,0,0),(0,)*61)
        packet=A.seal(rs,st)
        A.verify(rs,st,packet)
        identity=(snapshot(st),meta)
        ans,w=R.ask(st,meta,[q],ref)
        r=ans[0]
        identity+=(r,w)
        need(r['hex'] is None and packet[0]==5,'unexpected route')
        role,word=A.answer(st,q,r,packet)
        dense=O.densify([row[:3] for row in rs],'initial')
        raw,initial=O.problem([(*v[:4],row[3]) for row,v in zip(rs,dense,strict=True)],
                              (0,1,0,q[1],q[2]),grid)
        box=O.summed(raw)
        need(initial==r['old_hex'] and role=='replaced' and O.judge(box,word)['upper_ppq']*200<=10**15,
             'trusted delivery')
        entry=(rs,st,packet,box,word)
        if sign<0:states[name]=identity,entry
        else:
            first,other=states.pop(name)
            need(first==identity,'retained components differ')
            for (rows,s,p,b,h),(_,_,op,_,oh),label in ((entry,other,1),(other,entry,-1)):
                reject(A.verify,rows,s,op)
                # A counterfactual with no source check. Never deliver this output.
                claim,wrong=A.answer(s,q,r,op)
                result=O.judge(b,wrong)
                need(claim=='replaced' and wrong==oh and p!=op and result['lower_ppq']>199*10**13,
                     'counterfactual did not separate')
                records.append(dict(family=name,sign=label,base=meta['seal'],packet=p.hex(),
                    other_packet=op.hex(),word=h,other_word=wrong,correct=O.judge(b,h),
                    mispaired=result,source_reject=True))
    need(not states and len(records)==10,'missing pair')
    print(json.dumps(records,indent=2,sort_keys=True))

if __name__=='__main__':run()
