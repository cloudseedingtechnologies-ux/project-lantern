"""Regenerate negative and positive controls from one tiny submission. No I/O outside work."""
import copy, json, math, struct
from fractions import Fraction as Q
import receiver as n
from audit import (material, score, store, audit, example, recover, encode, sha, equal, dump,
                   IDS, GATES, PASS, HOLD, FAIL, NA, MANIFEST, FILES)

def tests(work):
    base=example()
    files,pins=material(base)
    controls=[]
    def record(name,expected,actual,**extra):
        controls.append(dict(id=name,expected=expected,actual=actual,**extra,**{'pass':equal(expected,actual)}))
    def run(name,subjects,expected,**opt):
        data,held=material(subjects)
        r=score(data,opt.get('pins',held))
        selected=dict(r['verdicts'],accept=r['certified_numerical_acceptance'])
        if 'heads' in r:
            for q,item in r['heads'].items():
                selected.update({q+'.'+k:v for k,v in item.items()})
        record(name,expected,{k:selected.get(k) for k in expected},observed=r['verdicts'],
               reasons=r['reasons'],heads={q:v.get('reason') for q,v in r.get('heads',{}).items() if v.get('reason')})
    def clone():
        return copy.deepcopy(base)
    def obj(c,q='q0'):
        return c[2]['heads'][q]
    def rebind(rec):
        proof=rec['proof']
        rec['proof']=n.seal(proof['binding'],proof['proof_kind'],proof['payload'])
    def replace(c,q,raw,observe=True,reproof=True):
        rec=obj(c,q)
        rec['output']=raw.hex()
        if observe:
            c[1]['heads'][q]['capture']=n.bind(rec['spec'],raw)
        if reproof:
            rec['proof']=n.evidence(rec['spec'],bytes.fromhex(rec['input']),raw,rec['spec']['registered_kind'])
            rec['task_label']=max(range(64),key=n.unpack(raw).__getitem__)
    run('all linked, dense retry accurate',base,dict(dict.fromkeys(GATES,PASS),sustainable=HOLD,accept=True,
        **{'q0.reference':'unresolved','q2.numerical':PASS,'q4.claim':PASS}))
    c=clone()
    del obj(c)['proof']
    run('proof absent',c,dict(numerical=PASS,certificate=HOLD,transfer=PASS,accept=False))
    c=clone()
    del obj(c)['output']
    run('delivered bytes absent',c,dict(numerical=HOLD,certificate=HOLD,agreement=HOLD,deadline=HOLD,accept=False))
    c=clone()
    del c[2]['heads']['q0']
    run('missing numerical object',c,dict(registration=HOLD,certificate=HOLD,accept=False))
    c=clone()
    del c[1]['heads']['q0']
    run('consumer record absent',c,dict(agreement=HOLD,accept=False))
    c=clone()
    replace(c,'q1',bytes(128),False,False)
    run('wrong bytes stale witness and proof',c,dict(transfer=PASS,agreement=FAIL,certificate=FAIL,numerical=FAIL,accept=False))
    c=clone()
    replace(c,'q1',bytes(128),True,False)
    run('fresh witness stale proof',c,dict(transfer=PASS,agreement=PASS,certificate=FAIL,numerical=FAIL,accept=False))
    rec=obj(c,'q1')
    rec['proof']['binding']=n.bind(rec['spec'],bytes(128))
    rebind(rec)
    run('edited output digest stale arithmetic',c,dict(certificate=FAIL,agreement=PASS,numerical=FAIL))
    c=clone()
    replace(c,'q1',bytes(128))
    run('honest proof of an incorrect computation',c,dict(certificate=PASS,numerical=FAIL,agreement=PASS,deadline=FAIL,
        accept=False,**{'q1.claim':FAIL,'q1.specified_fp':FAIL}))
    c_honest=clone()
    import toy
    binary=struct.pack('<256h',*([0]*128+[256]*64+[0]*64))
    spec=c_honest[0]['heads']['q1']
    spec['input_sha256']=sha(binary)
    obj(c_honest,'q1').update(spec=spec,input=binary.hex())
    replace(c_honest,'q1',toy.run(binary,False))
    run('honest active path omits all signal',c_honest,dict(agreement=PASS,numerical=FAIL,deadline=FAIL,
        certificate=PASS,accept=False,**{'q1.claim':FAIL,'q1.specified_fp':PASS}))
    run('substituted observer against detached custody',c,dict(transfer=PASS,agreement=FAIL,numerical=HOLD,accept=False),pins=pins)
    c=clone()
    replace(c,'q2',bytes(128))
    run('dense reroute inaccurate',c,dict(numerical=FAIL,certificate=FAIL,lineage=PASS,deadline=FAIL,accept=False))
    c=clone()
    old=bytes.fromhex(obj(c,'q3')['output'])
    replace(c,'q3',old[2:4]+old[:2]+old[4:])
    run('argmax flip despite small vector error',c,dict(numerical=PASS,certificate=PASS,downstream=FAIL,deadline=PASS,
        **{'q3.specified_fp':FAIL,'q3.target':0,'q3.label':1}))
    c=clone()
    for q in IDS:
        s=c[0]['heads'][q]
        s['task']=None
        obj(c,q)['spec']=s
        del obj(c,q)['task_label']
        obj(c,q)['proof']['binding']['task']=None
        rebind(obj(c,q))
        c[1]['heads'][q]['capture']['task']=None
    run('no registered task',c,dict(downstream=NA,certificate=PASS))
    c=clone()
    del obj(c,'q3')['task_label']
    run('missing task answer',c,dict(numerical=PASS,downstream=HOLD))
    for key,value in [('run','another'),('trial','another'),('query_id','q3'),('head',1),('head',False),
            ('precision','binary32le'),('shape',[8,32]),('mask',[True]*4),('attempt',2),('contract','loose'),
            ('algorithm','other'),('checker','other'),('build',{}),('score_exponents',[2,1,0,0])]:
        c=clone()
        obj(c)['spec']=dict(obj(c)['spec'],**{key:value})
        run('binding '+key+' '+str(value),c,dict(transfer=PASS,registration=FAIL,certificate=HOLD,accept=False))
    c=clone()
    obj(c)['input']='00'*512
    run('changed input bytes',c,dict(registration=FAIL,accept=False))
    c=clone()
    c[0]['timing']['deadline_ms']=10
    run('replaced registration',c,dict(registration=FAIL,transfer=PASS),pins=pins)
    run('fresh pins unsupported deadline switch',c,dict(registration=FAIL,transfer=PASS))
    c=clone()
    c[2]['timing']['deadline_ms']=10
    run('changed producer deadline',c,dict(deadline=FAIL,numerical=PASS))
    c=clone()
    rec=obj(c)
    rec['proof']['binding']['head']=1
    rebind(rec)
    run('proof belongs to a different head',c,dict(numerical=PASS,certificate=FAIL))
    for k in n.TERMS:
        c=clone()
        rec=obj(c)
        del rec['proof']['payload']['terms'][k]
        rebind(rec)
        run('omitted '+k,c,dict(certificate=FAIL,numerical=PASS,accept=False))
    c=clone()
    rec=obj(c)
    rec['proof']['payload']['terms']['hot_accumulation']='0'
    rebind(rec)
    run('understated hot error',c,dict(certificate=FAIL,numerical=PASS))
    c=clone()
    rec=obj(c)
    rec['proof']['payload']['bound']='1'
    rebind(rec)
    run('insufficient bound despite correct answer',c,dict(certificate=HOLD,numerical=PASS))
    for label,ref,want in [('contradiction',['1','2'],FAIL),('consistent',['0','3/40'],PASS),
                           ('reversed',['3','2'],FAIL),('excludes actual',['0','0'],FAIL)]:
        c=clone()
        c[1]['heads']['q0']['reference']=ref
        run('reference '+label,c,dict(certificate=want,numerical=PASS))
    c=clone()
    rec=obj(c,'q1')
    rec['proof']['payload'].update(deficit=['-100000','1'],verdict=HOLD)
    rebind(rec)
    run('straddling proof interval',c,dict(certificate=HOLD,numerical=PASS))
    rec['proof']['payload']['verdict']=PASS
    rebind(rec)
    run('straddling interval marked accepted',c,dict(certificate=FAIL,numerical=PASS))
    c=clone()
    rec=obj(c,'q4')
    rec['proof']['payload']['deficits'].pop()
    rebind(rec)
    run('omitted alternate completion',c,dict(numerical=PASS,certificate=FAIL))
    c=clone()
    rec=obj(c,'q4')
    s=c[0]['heads']['q4']
    s['delta_q8']=[0,32000]
    rec['spec']=s
    replace(c,'q4',bytes.fromhex(rec['output']))
    run('actual correct universal false',c,dict(numerical=PASS,certificate=PASS,accept=False,**{'q4.claim':FAIL}))
    c=clone()
    rec=obj(c,'q2')
    a=n.analyze(bytes.fromhex(rec['input']),bytes.fromhex(rec['output']),True)
    p=rec['proof']['payload']
    fine=n.root_upper(a['term2']['fallback_arithmetic']*2**48)/2**24
    record('tighter upper bound really is smaller',True,fine<n.rational(p['terms']['fallback_arithmetic']))
    p['terms']['fallback_arithmetic']=str(fine)
    p['bound']=str(sum(map(n.rational,p['terms'].values())))
    rebind(rec)
    run('tighter valid arithmetic enclosure',c,dict(certificate=PASS,accept=True))
    for q in ('q1','q4'):
        c=clone()
        c[1]['heads'][q]['reference']=['1000','1000']
        run('reference excludes actual '+q,c,dict(certificate=FAIL,accept=False))
    c=clone()
    c[1]['heads']['q4']['task_label']=5
    run('extra observer field',c,dict(agreement=FAIL,accept=False))
    c=clone()
    c[0]['heads']['q4']['delta_q8']=[0,32767]
    obj(c,'q4')['spec']=c[0]['heads']['q4']
    run('hidden completion exceeds i16',c,dict(registration=FAIL,accept=False))
    for label,b in [('nonfinite',bytes.fromhex('007e')+bytes(126)),('truncated',bytes(127))]:
        c=clone()
        replace(c,'q3',b,True,False)
        run(label,c,dict(numerical=FAIL,certificate=FAIL,accept=False))
    c=clone()
    c[2]['lineage']['work'].reverse()
    c[2]['timing']['spans'].reverse()
    run('permuted physical rows',c,dict(lineage=PASS,agreement=PASS,accept=True))
    c=clone()
    c[2]['lineage']['work'].pop()
    run('missing work',c,dict(lineage=FAIL,accept=False))
    c=clone()
    # Shift a span across a different worker's start in both transcripts.
    for u in c[1:]:
        for span in u['timing']['spans']:
            if span[0]=='q1.a1.c1':
                span[4]=440000
    run('logical order disagrees with clock',c,dict(agreement=FAIL,accept=False))
    for label,change in [('extra member',dict(extra=b'{}')),('stale manifest',{'response.json':b'{}'})]:
        updated=dict(files,**change)
        record(label,FAIL,score(updated,pins)['verdicts']['transfer'])
    record('absent custody',dict(dict.fromkeys(GATES,HOLD),transfer=PASS),score(files,None)['verdicts'])
    for label,raw in [('duplicate keys',b'{"a":1,"a":1}'),('nan',b'{"a":NaN}'),('float',b'{"a":0.1}')]:
        updated=dict(files,**{'response.json':raw})
        updated[MANIFEST]=encode({k:sha(updated[k]) for k in FILES})
        record(label,FAIL,score(updated,pins)['verdicts']['registration'])
    e=Q(1./11)
    y=1-e
    record('nearest multiplication false acceptance',[True,HOLD,FAIL],[float(e)*11==1,n.gate(e,1),n.classify(100*e*e-y*y,100*e*e-y*y)])
    record('both endpoint equalities',['consistent','unresolved',PASS],[n.reference(0,1,1),n.reference(1,2,1),n.gate(Q(1,11),1)])
    for label,x in [('exact zero',0),('smallest positive half',2**-24)]:
        a=n.analyze(bytes(512),struct.pack('<64e',*[x]*64),True)
        record(label,PASS if x==0 else FAIL,a['decision'])
    for t in (9,11,11+1/128):
        a=n.analyze(struct.pack('<256h',*([2560]*256)),struct.pack('<64e',*[t]*64),True)
        record('boundary '+str(t),PASS if t<=11 else FAIL,a['decision'])
    # Same content through a new copy, changed and re-pinned by a hypothetical unreliable authority.
    run('indistinguishable history, original bytes reproduced',clone(),dict(agreement=PASS,certificate=PASS,accept=True))
    fixture=work/'example'
    store(fixture,base)
    sub=fixture/'submission'
    cust=fixture/'custody/pins.json'
    incomplete=work/'interrupted'
    incomplete.mkdir()
    for k,b in files.items():
        (incomplete/k).write_bytes(b[:200] if k=='response.json' else b)
    before={p.name:sha(p.read_bytes()) for p in incomplete.iterdir()}
    record('partial receipt',FAIL,audit(incomplete,cust)['verdicts']['transfer'])
    clean=recover(incomplete,sub,cust,work/'recovery')
    record('fresh receiver replay',[True,True],[equal(clean,score(files,pins)),before=={p.name:sha(p.read_bytes()) for p in incomplete.iterdir()}])
    try:
        recover(incomplete,sub,cust,work/'recovery')
    except FileExistsError:
        refused=True
    else:
        refused=False
    record('recovery destination exists',True,refused)
    return controls

