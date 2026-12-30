"""Replay the frozen conditional encoding on the 142 already-seen cases."""
from pathlib import Path
from time import process_time_ns as now
from itertools import combinations
from hashlib import sha256
from collections import Counter
import json,sys,os
HERE=Path(__file__).resolve().parent
PIN="c01d90f18f383313b90dcc3dcb10eee80ebb11ab52a183d8285a658e2484c82c"
if sha256((HERE/'reuse.py').read_bytes()).hexdigest()!=PIN:raise ValueError('code changed')
sys.path.insert(0,str(HERE))
import reuse as A
from reuse import D,E,K,R,need
from final_test import ROOT,O,streams,fresh,panel,read

def reject(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise ValueError('invalid declaration accepted')

def controls(poly):
    # Exhaust all 8191 subsets of ordered alphabets through 12 positions.
    count=0
    for n in range(13):
        for k in range(n+1):
            seen=set()
            for ids in combinations(range(n),k):
                r=A.rank(ids)
                need(r not in seen and A.unrank(n,k,r)==set(ids),'subset round trip')
                seen.add(r)
                count+=1
    cases={}
    def example(name,vectors,expected=None,masses=None):
        rs=[((i%17-8,i//17-3,0),(0,)*61,tuple(v),1 if not masses else masses[i])
            for i,v in enumerate(vectors)]
        st,meta=R.seal(rs,poly)
        n,packet=A.conditional(rs,st)
        chosen=A.seal(rs,st)
        A.verify(rs,st,chosen)
        if expected is not None:need(n==expected,'byte boundary')
        need((packet is None)==(n>64),'cap')
        if packet is not None:
            need(A.unpack(st,packet)==sorted(v for a,b,v,m in rs),'reconstruction')
            for bad in (b'',packet[:-1],packet+b'\0',b'\x06\0\0',
                        b'\x05\x80\0',b'\x05\xff\xff\x03',b'\0'*65):
                reject(A.unpack,st,bad)
        cases[name]=dict(arm=meta['arm'],bits=st.side.bits,bytes=A.costs(rs,st),
                         conditional=None if packet is None else packet.hex(),chosen=chosen.hex())
    example('zero',[[0]*64],2)
    example('all_33_integers',[[x]+[0]*63 for x in range(-16,17)])
    example('same_bin_and_ties',[[v]+[0]*63 for v in [1,2,2,3,3,4,4]])
    example('positive_count_192',[[v]*64 for v in (1,2,3)])
    example('weighted',[[16,5]+[0]*62,[-16,-4]+[0]*62],masses=(1,2))
    for m in (248,249):
        rows=[[s]*(62+(i==0 and m==249))+[0]*(2-(i==0 and m==249))
              for i,s in enumerate([-13,5,9,13])]+[[0]*64]
        example('active'+str(m),rows,64+(m==249))
    need(cases['active248']['chosen']!='00' and cases['active249']['chosen']=='00','cap control')
    need(cases['same_bin_and_ties']['conditional'].startswith('06'),'cut example')
    return dict(subset_checks=count,cases=cases)

def evaluate():
    poly=R.coeffs(ROOT/'sources')
    basis=O.poly_grid(O.files_from(ROOT/'drive')['v22/poly.json'])
    tests=controls(poly)
    items=list(streams())+[(f'groups{k}',w,rs,q) for k,w,rs,q in fresh()]+[
        (f'final{k}',w,rs,q) for k,w,rs,q in panel()]
    history=sum((read(k+'.json') for k in ('aggregate/proofs','axis/extra_proofs',
        'sparse64/width_proofs','factor64/proofs','final64/proofs')),[])
    old=iter(read('final64/rows.json'))
    rows=[];costs=[];samples=[];neg=Counter();witness=None
    for i,((name,w,rs,qs),ref) in enumerate(zip(items,history,strict=True)):
        st,meta=R.seal(rs,poly)
        new=A.seal(rs,st)
        A.verify(rs,st,new)
        prior=D.seal(rs,st)
        sizes=A.costs(rs,st)
        need(new!=b'\0' and len(new)==min(sizes.values()),'cost or cap')
        # Explicit declaration check from source against a changed byte.
        corrupt=new[:-1]+bytes([new[-1]^1])
        reject(A.verify,rs,st,corrupt);neg['changed_packet_rejected']+=1
        if new[0]>=5:
            for bad in (new[:-1],new+b'\0',b'\x05\x80',b'\x06\0\0',b'\x05'+b'\0'*64):
                reject(A.decode,st,bad);neg['malformed_rejected']+=1
        try:altered=A.decode(st,corrupt)
        except ValueError:pass
        else:
            if altered is not None and altered!=A.decode(st,new):
                neg['changed_but_parseable_with_valid_total']+=1
                if witness is None:witness=dict(stream=i,original=new.hex(),changed=corrupt.hex())
        extra=A.decode(st,new)
        answer,trace=R.ask(st,meta,qs,ref)
        vals=[list(t[2]) for t in sorted(rs,key=lambda t:(t[2],t[0],t[1],t[3]))]
        dense=O.densify([x[:3] for x in rs],'initial')
        values=[(*row[:4],t[3]) for row,t in zip(dense,rs,strict=True)]
        samples.append((rs,st,qs,answer,prior,new))
        group=('controls' if i<34 else 'width' if i<46 else 'directions' if i<58 else 'final')
        costs.append(dict(stream=i,group=group,name=name,arg=w,arm=meta['arm'],
            width=sizes,prior=prior.hex(),new=new.hex(),side_bytes=sum(map(len,st.side.codes))+len(st.side.deltas),
            extended_seal=R.phash(['conditional-v1',meta['seal'],new.hex()])))
        for q,t in zip(qs,answer,strict=True):
            role,h=A.answer(st,q,t,new)
            oldrole,oldh=D.answer(st,q,t,prior)
            need(h is not None and (oldh is None or oldh==h),'lost delivery')
            record=next(old)
            need(record['answer']==oldh and record['method']==oldrole and record['group']==group
                 and record['label']==name and record['width']==w and record['key']==list(q[0])
                 and record['cost']==sizes['dictionary'],'wrong legacy row')
            need(K.box(extra,q)==E.attention(st,q,vals),'exact weighted totals')
            raw,initial=O.problem(values,(*q[0][3:],q[1],q[2]),basis)
            need(t['old_hex']==initial==record['old'],'D64 replay')
            bounds=O.summed(raw)
            before=O.judge(bounds,initial)
            after=O.judge(bounds,h)
            need(after['status']=='PASS' and ((h==initial)==(before['status']=='PASS')),'accuracy')
            if h!=initial:
                need(after['upper_ppq']*200<=10**15 and h==record['uncapped_mean'],'replacement')
            rows.append(dict(stream=i,group=group,key=q[0],arg=w,old=oldrole,new=role,
                             base=before['status'],hex=h,after=after))
    need(len(rows)==142 and len(costs)==70 and next(old,None) is None,'coverage')
    summary={}
    for g in ('controls','width','directions','final'):
        sub=[t for t in rows if t['group']==g];cost=[t for t in costs if t['group']==g]
        newbytes=[len(t['new'])//2 for t in cost]
        summary[g]=dict(calls=len(sub),old=Counter(t['old'] for t in sub),
            updated=Counter(t['new'] for t in sub),original=Counter(t['base'] for t in sub),
            packet_range=[min(newbytes),max(newbytes)],tags=Counter(t['new'][:2] for t in cost),
            worst_changed_ppq=max(t['after']['upper_ppq'] for t in sub if t['new']=='replaced'))
    summary['negative_controls']=neg
    summary['parseable_tamper']=witness
    need(witness is not None,'missing example of a parseable altered packet')
    return dict(summary=summary,controls=tests,packets=costs,rows=rows),samples

def measure(samples):
    stats=[]
    for r in range(6):
        for method in ((D,A) if r%2==0 else (A,D)):
            prep=invoke=count=0
            for rs,st,qs,old,prev,now_packet in samples:
                begin=now()
                packet=method.seal(rs,st)
                mid=now()
                results=[method.answer(st,q,t,packet) for q,t in zip(qs,old,strict=True)]
                end=now()
                need(packet==(prev if method is D else now_packet),'timing drift')
                count+=sum(y is not None for _,y in results)
                prep+=mid-begin;invoke+=end-mid
            stats.append(dict(round=r,method=method.__name__,prep_ns=prep,answer_ns=invoke,
                              total_ns=prep+invoke,delivered=count))
    return dict(python=sys.version.split()[0],clock='process_time_ns',streams=len(samples),calls=142,rows=stats)

def write(path,data):
    with path.open('x') as out:
        json.dump(data,out,indent=2,sort_keys=True)
        out.write('\n')

if __name__=='__main__':
    os.umask(0o077)
    data,samples=evaluate()
    if sys.argv[1:]==['--record']:
        for key,value in data.items():write(HERE/(key+'.json'),value)
        write(HERE/'timing.json',measure(samples))
    elif sys.argv[1:]==['--timing']:
        print(json.dumps(measure(samples),sort_keys=True))
    elif sys.argv[1:]:raise SystemExit('audit.py [--record | --timing]')
    for key,value in data.items():
        need(R.canonical(json.loads((HERE/(key+'.json')).read_bytes()))==R.canonical(value),
            'replay mismatch in '+key)
    print(json.dumps(data['summary'],sort_keys=True))
