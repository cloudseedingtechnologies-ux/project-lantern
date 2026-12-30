"""End-to-end controls added for 1.2. Preserve both before and after receipts."""
from fractions import Fraction as Q
from pathlib import Path
import hashlib
import json
import random
import struct
import audit
import linkage
import receiver as n
import oracle12
import numerics as ar
import w142
from references import choose, copy_json, rebuild, fixtures, boundary, QS
from numerics import PASS, FAIL, HOLD, NA, need

def integrated():
    rows=[]
    def inspect(name,c,q,expected,pins=None,**extra):
        data,base=audit.material(c)
        result=audit.score(data,base if pins is None else pins)
        h=result.get('heads',{}).get(q,{})
        tm=result.get('time',{})
        stock=dict(result['verdicts'])
        for k,v in h.items():
            stock['head.'+k]=v
        stock.update(tm.get('counts',{}),accepted=result['certified_numerical_acceptance'])
        stock['known_bad']=tm.get('known_incorrect_deliveries')
        stock['eligible']=result.get('cross_checks',{}).get('per_query',{}).get(q)
        stock['measured_delivery']=result.get('evidence',{}).get('delivered_numerical')
        actual={k:stock.get(k) for k in expected}
        rows.append(choose(name,expected,actual,**extra))
        return result
    def head(**kw):
        return {'head.'+k:v for k,v in kw.items()}

    # Known contradictory evidence is retained across unrelated omissions.
    for name in ('missing-conflict','proved-conflict'):
        present=name=='proved-conflict'
        for edit in ('none','clock','phase','sibling','meter','work'):
            c=fixtures(name)
            o,r=c[1:]
            if edit=='clock': del o['timing']['clock']
            if edit=='phase': del o['timing']['phase_counts']['hot']
            if edit=='sibling': del r['heads']['q2']
            if edit=='meter': del o['timing']['meters']['rss_peak_bytes']
            if edit=='work': r['lineage']['work'].pop()
            proof=PASS if present else HOLD
            expect=dict(transfer=PASS,certificate=FAIL,accepted=False,
                        **head(numerical=PASS,reference_consistency=FAIL,proof_presence=proof,
                               proof_verification=proof,claim=proof,agreement=PASS,reference=NA))
            inspect(f'{name}.{edit}',c,'q1',expect)
    for q in QS:
        c=fixtures('clean')
        pins=audit.material(c)[1]
        c[1]['heads'][q]['reference']=['1000','1000']
        del c[2]['heads'][q]['proof']
        inspect('observer-rewritten.'+q,c,q,
                dict(transfer=PASS,agreement=FAIL,certificate=HOLD,accepted=False,numerical=PASS,
                     **head(reference_consistency=HOLD,delivered_numerical=HOLD,proof_presence=HOLD,
                            delivered_downstream=HOLD)),pins)
        inspect('observer-unpinned.'+q,c,q,
                dict(transfer=PASS,agreement=HOLD,certificate=HOLD,accepted=False,numerical=PASS,
                     **head(reference_consistency=HOLD,delivered_numerical=HOLD,proof_presence=HOLD)),
                     {'plan.json':pins['plan.json']})
        c[1]['heads'][q]['capture']['output_sha256']='1'*64
        inspect('consumer-mismatch.'+q,c,q,
                dict(agreement=FAIL,numerical=PASS,certificate=HOLD,accepted=False,
                     **head(reference_consistency=HOLD,proof_presence=HOLD,agreement=FAIL,delivered_numerical=HOLD)))
        c[1]['heads'][q]['reference']=['1','0']
        inspect('unusable-malformed-ref.'+q,c,q,dict(agreement=FAIL,certificate=FAIL,accepted=False,
                **head(reference_consistency=FAIL,proof_presence=HOLD)))

    # A well-formed high reference and a verified wide proof never imply the same thing.
    c=fixtures('clean')
    broad=inspect('wide-budget-ref',c,'q0',dict(certificate=PASS,accepted=True,
                  **head(reference_consistency=PASS,bound_vs_reference='unresolved',claim=PASS)))
    upper=broad['heads']['q0']['bound']
    c[1]['heads']['q0']['reference']=['0',upper]
    inspect('ceiling-touch-high',c,'q0',dict(accepted=True,**head(bound_vs_reference='consistent',reference_consistency=PASS)))
    c[1]['heads']['q0']['reference']=[upper,'10']
    inspect('lo-equals-bound-yet-inconsistent',c,'q0',
            dict(certificate=FAIL,accepted=False,**head(bound_vs_reference='unresolved',reference_consistency=FAIL,
                 proof_verification=PASS,claim=PASS)))
    c[1]['heads']['q0']['reference']=['1000','1000']
    inspect('reference-impossible',c,'q0',dict(certificate=FAIL,accepted=False,
            **head(bound_vs_reference='contradiction',reference_consistency=FAIL,claim=PASS)))
    c=fixtures('clean')
    pr=c[2]['heads']['q0']['proof']
    pr['payload']['bound']='10'
    c[2]['heads']['q0']['proof']=n.seal(pr['binding'],'budget',pr['payload'])
    inspect('proved-loose-budget',c,'q0',dict(certificate=HOLD,accepted=False,numerical=PASS,
            **head(reference_consistency=PASS,proof_verification=PASS,bound_vs_reference='consistent',claim=HOLD)))

    # Nonzero exact absolute-error endpoint 1, with inclusive 10% relative tolerance.
    binary=struct.pack('<256h',*([2560]*256))
    z=struct.pack('<64e',9.,*([10.]*63))
    c=rebuild(fixtures('clean'),'q1',binary=binary,returned=z)
    for label,ref,expected in (
        ('both',['1','1'],PASS),('lower',['1','5'],PASS),('upper',['0','1'],PASS),
        ('tiny-below',['0',str(Q(2**136-1,2**136))],FAIL),
        ('tiny-above',[str(Q(2**136+1,2**136)),'2'],FAIL),
        ('none',None,HOLD)):
        c[1]['heads']['q1']['reference']=ref
        inspect('closed-interval.'+label,c,'q1',
                dict(numerical=PASS,certificate=expected,accepted=expected==PASS,
                     **head(error2='1',proof_verification=PASS,reference_consistency=expected,
                            specified_fp=FAIL,claim=PASS)))
    c=fixtures('clean')
    c[2]['heads']['q1']['proof']=n.seal(c[1]['heads']['q1']['capture'],'direct',
                                          dict(deficit=['-1000000','1'],verdict=HOLD))
    inspect('direct-straddles',c,'q1',dict(numerical=PASS,certificate=HOLD,accepted=False,
            **head(proof_presence=PASS,proof_verification=HOLD,claim=HOLD)))
    c[1]['heads']['q1']['reference']=['1000','1000']
    inspect('indeterminate-and-conflict',c,'q1',dict(numerical=PASS,certificate=FAIL,accepted=False,
            **head(proof_presence=PASS,proof_verification=HOLD,reference_consistency=FAIL,claim=HOLD)))
    for label in ('first','second'):
        b=boundary(label)
        c=rebuild(fixtures('clean'),'q1',binary=b)
        out=bytes.fromhex(c[2]['heads']['q1']['output'])
        oracle=oracle12.analyze(b,out,'active',['0','10'])
        exact=ar.analyze(b,out,False)
        need(oracle['decision']==PASS and oracle['deficit']==0 and
             oracle['target2']==100*oracle['error2'],'wrong equality fixture')
        inspect('decimal-disagreement.'+label,c,'q1',
                dict(numerical=PASS,certificate=PASS,downstream=PASS,accepted=True,
                     **head(deficit='0',point_disagreement=True,decimal70=FAIL,decimal120=PASS,specified_fp=PASS)),
                decimal_gaps=[exact['gap70'],exact['gap120']], rational_error2=str(oracle['error2']))
        # Adjacent representable word on either side, checked by the separate integer oracle.
        w=list(struct.unpack('<64H',out))
        for direction in (-1,1):
            alt=struct.pack('<64H',w[0]+direction,*w[1:])
            c=rebuild(c,'q1',binary=b,returned=alt)
            other=oracle12.analyze(b,alt,'active')
            decision=other['decision']
            need(other['deficit']!=0,'expected strict decision')
            inspect(f'decimal-neighbor.{label}.{direction}',c,'q1',
                    dict(numerical=decision,certificate=PASS,accepted=decision==PASS,
                         **head(point_disagreement=False,decimal70=decision,decimal120=decision,
                                deficit=str(other['deficit']),specified_fp=FAIL)))
    for label,mut in (
        ('wrong',None), ('missing_offer','offer'), ('missing_outcome','outcome'),
        ('coverage_gap','coverage'), ('missing_phase','phase'), ('reference','reference'), ('early','early')):
        c=fixtures('known-wrong')
        t=c[1]['timing']
        if mut=='offer': del t['offers_ns']['q1']
        if mut=='outcome': del t['outcomes']['q1']
        if mut=='coverage': t['coverage']['cpu1']=[[0,600000],[600001,3000000]]
        if mut=='phase': del t['phase_counts']['cold']
        if mut=='reference': c[1]['heads']['q1']['reference']=['1000','1000']
        if mut=='early': t['outcomes']['q1']=['done',1001000]
        expect=dict(numerical=FAIL,certificate=FAIL if mut=='reference' else PASS,accepted=False,deadline=FAIL,
                    sustainable=FAIL,possible_on_time_upper=5,known_bad=['q1'],incorrect=int(mut!='outcome'),
                    correct_on_time=5,**head(claim=FAIL,proof_verification=PASS))
        inspect('known-wrong.'+label,c,'q1',expect)
    for t,expect in ((1000,FAIL),(199999,FAIL),(200000,PASS),(200001,PASS)):
        c=fixtures('clean')
        c[1]['timing']['outcomes']['q0']=['done',t]
        inspect(f'close.{t}',c,'q0',dict(numerical=PASS,deadline=expect,agreement=expect,eligible=expect,
                correct_on_time=6 if expect==PASS else 5,accepted=expect==PASS))
    inspect('early-with-missing-phase',fixtures('timing-conflict'),'q0',
            dict(numerical=PASS,deadline=FAIL,agreement=FAIL,eligible=FAIL,correct_on_time=5,accepted=False))
    return rows



def finite():
    rows=[]
    for origin in (-32768,32767,404,0,-1):
        left,right=-32768-origin,32767-origin
        c=fixtures('clean')
        b=bytearray.fromhex(c[2]['heads']['q4']['input'])
        struct.pack_into('<h',b,258,origin)
        b=bytes(b)
        c[1]['heads']['q4']['reference']=['0','1000']
        # Full 32-entry declared list. The actual input need not be the first.
        ds=list(dict.fromkeys([left,right,0]+[i for i in range(left,left+32)]))[:32]
        c=rebuild(c,'q4',binary=b,ds=ds)
        z=bytes.fromhex(c[2]['heads']['q4']['output'])
        defs=[oracle12.analyze(b,z,'active',['0','1000'],d)['deficit'] for d in ds]
        want=dict(identity=PASS,certificate=PASS,completion_count=32,worst_deficit=str(max(defs)),
                  worst_delta=ds[defs.index(max(defs))],reference_consistency=PASS,proof_verification=PASS,
                  numerical=PASS if defs[ds.index(0)]<=0 else FAIL,claim=PASS if max(defs)<=0 else FAIL)
        obs=audit.score(*audit.material(c))['heads']['q4']
        rows.append(choose(f'finite.extremes.{origin}',want,{k:obs[k] for k in want},domain=ds))
        for label,alternate in (
            ('lower', [0,left-1]), ('upper',[0,right+1]), ('duplicate',[0,right,right]),
            ('boolean',[0,True]), ('single',[0]), ('no-zero',[1,2]), ('oversize',list(range(33)))):
            edited=copy_json(c)
            for s in (edited[0]['heads']['q4'],edited[2]['heads']['q4']['spec']):
                s['delta_q8']=alternate
            result=audit.score(*audit.material(edited))
            rows.append(choose(f'finite.reject.{origin}.{label}',[FAIL,False],
                               [result['verdicts']['registration'],result['certified_numerical_acceptance']]))
        if origin in (-32768,32767,404,0):
            old=audit.example(n.V11)
            old=rebuild(old,'q4',binary=b,ds=ds)
            result=audit.score(*audit.material(old))
            rows.append(choose(f'finite.original-limit.{origin}',FAIL,result['verdicts']['registration']))
        # The proof array is ordered, even if two domains have the same set.
        if len(set(defs))>1:
            edited=copy_json(c)
            pr=edited[2]['heads']['q4']['proof']
            pr['payload']['deficits'].reverse()
            edited[2]['heads']['q4']['proof']=n.seal(pr['binding'],'finite',pr['payload'])
            result=audit.score(*audit.material(edited))
            rows.append(choose(f'finite.permuted-values.{origin}',FAIL,result['heads']['q4']['proof_verification']))
    # An actual-input reference is not a reference for the changed completions.
    c=fixtures('clean')
    rec=c[2]['heads']['q4']
    b=bytes.fromhex(rec['input'])
    c[1]['heads']['q4']['reference']=['0','1/10']
    ds=[0,32767-ar.origin(b)]
    rebuild(c,'q4',ds=ds)
    result=audit.score(*audit.material(c))
    row=result['heads']['q4']
    expected=dict(numerical=PASS,reference_consistency=PASS,certificate=PASS,proof_verification=PASS,
                  claim=FAIL,certified_numerical_acceptance=False)
    rows.append(choose('finite.true-input-versus-universal',expected,{k:row[k] for k in expected}))
    c[1]['heads']['q4']['reference']=['10','1000']
    h=audit.score(*audit.material(c))['heads']['q4']
    rows.append(choose('finite.wrong-input-reference',[FAIL,FAIL,PASS,FAIL],
                [h['reference_consistency'],h['certificate'],h['proof_verification'],h['claim']]))
    return rows


def file_controls(work):
    checks=[]
    work.mkdir()
    p=work/'complete'
    audit.store(p,fixtures('missing-conflict'))
    sub,anchors=p/'submission',p/'custody/pins.json'
    names=(*audit.FILES,audit.MANIFEST)
    def snapshot(root):
        return {x.relative_to(root).as_posix():n.sha(x.read_bytes()) for x in root.rglob('*') if x.is_file()}
    untouched=snapshot(p)
    for name in names:
        partial=work/('partial-'+name)
        partial.mkdir()
        for f in names:
            data=(sub/f).read_bytes()
            (partial/f).write_bytes(data[:len(data)//2] if name==f else data)
        before=snapshot(partial)
        out=work/('recover-'+name)
        receipt=audit.recover(partial,sub,anchors,out)
        snapshot1=json.loads((out/'interrupted.json').read_bytes())
        actual=[snapshot1['verdicts']['transfer'],receipt['verdicts']['transfer'],
                receipt['verdicts']['certificate'],receipt['heads']['q1']['reference_consistency'],
                receipt['heads']['q1']['proof_verification'],receipt['certified_numerical_acceptance'],
                snapshot(partial)==before,snapshot(sub)==snapshot(out/'fresh'),snapshot(p)==untouched]
        checks.append(choose('recover.partial.'+name,[FAIL,PASS,FAIL,FAIL,HOLD,False,True,True,True],actual))
    for label,dest in (('existing',out),('inside-clean',sub/'inside'),('inside-partial',partial/'inside')):
        try:
            audit.recover(partial,sub,anchors,dest)
        except (FileExistsError,ValueError):
            refused=True
        else:
            refused=False
        checks.append(choose('recover.refuse.'+label,[True,True,True],
                            [refused,snapshot(p)==untouched,snapshot(partial)==before]))
    for k,value in (('missing',None),('empty',b''),('null',b'null'),('broken',b'{"plan.json":123'),
                    ('duplicate',b'{"observer.json":"1","observer.json":"2"}'),
                    ('unknown',b'{"extra":"unknown"}'),('wrong-key',b'{"plan.json":false}'),
                    ('byte-pin',b'[]'),('empty-map',b'{}')):
        pin=work/(k+'.json')
        if value is not None:
            pin.write_bytes(value)
        result=audit.audit(sub,pin)
        expected=HOLD if k in ('missing','empty-map') else FAIL
        checks.append(choose('custody.'+k,[PASS,expected,False],
                      [result['verdicts']['transfer'],result['verdicts']['registration'],
                       result['certified_numerical_acceptance']]))
    misplaced=work/'moved'
    audit.store(misplaced,fixtures('clean'))
    original=snapshot(misplaced)
    try:
        audit.recover(partial,misplaced/'submission',anchors,work/'declined')
    except ValueError:
        candidate=json.loads((work/'declined/candidate.json').read_bytes())
        inspected=(candidate['verdicts']['agreement']==FAIL and not (work/'declined/fresh').exists())
    else:
        inspected=False
    checks.append(choose('recover.mismatched-anchors',[True,True,True],
                  [inspected,snapshot(misplaced)==original,snapshot(p)==untouched]))
    # A self-consistent transfer manifest alone cannot change the detached observer pin.
    files,pins=audit.material(fixtures('clean'))
    wrong=audit.inventory(sub)
    result=audit.score(wrong,pins)
    checks.append(choose('custody.recalculated-manifest',[PASS,FAIL,HOLD,False],
                  [result['verdicts']['transfer'],result['verdicts']['agreement'],
                   result['heads']['q1']['reference_consistency'],result['certified_numerical_acceptance']]))
    return checks


def linkage_campaign():
    """Seeded stress on the full registered chronology. Each prefix has a known consequence."""
    rng=random.Random(72519)
    base=copy_json(audit.example())
    receipt=hashlib.sha256()
    mismatch=[]
    count=0
    def test(records,expected,per):
        nonlocal count
        out=linkage.evaluate(*records)
        actual=[out[k] for k in ('agreement','deadline','resources')]
        if actual!=expected or out['per_query']!=per:
            mismatch.append(dict(index=count,expected=expected,per=per.copy(),actual=out))
        count+=1
        receipt.update(n.encode(out)+b'\n')
    for _ in range(220):
        p,o,r=all_records=copy_json(base)
        shifts=[rng.randrange(-3000,3001) for j in range(20)]
        for source in (o,r):
            for i,row in enumerate(source['timing']['spans']):
                row[4]+=shifts[2*i]
                row[5]+=shifts[2*i+1]
            rng.shuffle(source['timing']['spans'])
            rng.shuffle(source['lineage']['work'])
            rng.shuffle(source['lineage']['terminals'])
        for row in o['timing']['outcomes'].values():
            row[1]+=rng.randrange(-3000,3001)
        o['timing']['meters']['cpu_ns']=sum(a[5]-a[4] for a in o['timing']['spans'])
        per=dict.fromkeys(p['heads'],PASS)
        test(all_records,[PASS,PASS,PASS],per)
        a=rng.choice(list(p['heads']))
        for source in (o,r):
            for k in ('work','terminals'):
                source['lineage'][k]=[row for row in source['lineage'][k] if row['query_id']!=a]
            source['timing']['spans']=[row for row in source['timing']['spans'] if row[1]!=a]
        del o['timing']['outcomes'][a]
        per[a]=HOLD
        test(all_records,[HOLD,HOLD,HOLD],per)
        b=rng.choice([q for q in p['heads'] if q!=a])
        o['timing']['outcomes'][b]=['done',p['timing']['schedule'][b]]
        per[b]=FAIL
        test(all_records,[FAIL,FAIL,HOLD],per)
        del o['timing']['phase_counts']['cold']
        o['timing']['meters']['app_read_bytes']=rng.randrange(3072)
        test(all_records,[FAIL,FAIL,FAIL],per)
    return dict(seed=72519,cases=count,matched=count-len(mismatch),probes_sha256=receipt.hexdigest(),mismatches=mismatch)


def capture_controls(root):
    """Independent bad-transcript tests. Changes are in memory only."""
    import check_gap
    logs=root/'evidence'
    tests=[]
    data=(logs/'native/original-O0.txt').read_bytes()
    lines=data.splitlines(keepends=True)
    parts=lines[0].split()
    for label,new in (('drop',lines[:-1]),('dupe',lines+[lines[0]]),
                      ('unknown',[b'other '+lines[0]]+lines[1:])):
        tests.append((label,w142.read,b''.join(new)))
    for label,index,bad in (('infinite',-1,struct.pack('<d',float('inf')).hex().encode()+parts[-1][16:]),
                            ('extra-tail',-1,parts[-1][:-16]+struct.pack('<d',1.).hex().encode()),
                            ('wrong-format',-1,b'0'*1024),('scale',5,b'0'*16),('short',-1,b'0'*16),
                            ('incomplete-bound',-3,b'0'*16),('gate',4,b'2'),('mode',2,b'9')):
        fields=parts.copy()
        fields[index]=bad
        tests.append((label,w142.read,b' '.join(fields)+b'\n'+b''.join(lines[1:])))
    gap=(logs/'gap/original-O0.txt').read_bytes().splitlines(keepends=True)
    tests.extend([('gap-omission',check_gap.parse,b''.join(gap[1:])),
                  ('gap-duplicate',check_gap.parse,b''.join([gap[0],*gap])),
                  ('gap-claim',check_gap.parse,b''.join(gap).replace(b' 1 1\n',b' 1 0\n',1))])
    results=[]
    for name,parse,b in tests:
        try:
            parse(b)
        except (ValueError,OverflowError):
            rejected=True
        else:
            rejected=False
        results.append(choose('native.transcript.'+name,True,rejected))
    return results

