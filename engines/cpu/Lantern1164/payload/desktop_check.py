"""Post-capture observer for the rc1 grid. No native calls. Use an extracted, verified rc1 kit."""
from pathlib import Path
import csv,io,sys,struct,hashlib,json
from fractions import Fraction as F
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import recheck
from stream import sha,read,parse,parse_row,check,samples,canonical
from gate import Q
ROOTPIN='068e2da0a859c6e757ead81353b30f03ac2262741dd28c82ae059dd4d8a3f56a'
def wireparts(frame):
    parts=[]
    while frame:
        n=struct.unpack_from('<I',frame)[0];parts.append(frame[4:4+n]);frame=frame[4+n:]
    check(len(parts)==8,'packet count')
    return parts
def policies(proof,tags):
    L=sum(a for g,a,b in proof);U=sum(b for g,a,b in proof)
    result={}
    for label,(g,a,b) in zip(tags,proof,strict=True):
        if label in result:
            check(result[label][0]==(g,a,b),'tied inputs')
            continue
        lo=F(a*Q//U,Q);hi=min(F(1),F(-((-b*Q)//L),Q))
        c=F(a+b,L+U)
        result[label]=((g,a,b),(c,lo,hi,max(c-lo,hi-c)))
    return {k:item[1] for k,item in result.items()}
def rejudge(kit,inputs,bundle):
    pins={name:digest for digest,name in (l.split('  ',1) for l in read(kit/'SHA256SUMS',ROOTPIN).decode().splitlines())}
    for name in ('reference.py','crosscheck.py','judge.py','weights.py','metrics.py','wire.py','sources.py'):
        read(kit/name,pins[name])
    sys.path.insert(0,str(kit.resolve()))
    import reference as R,metrics as M,weights,judge,wire
    for module in (R,M,weights,judge,wire):
        check(Path(module.__file__).resolve().parent==kit.resolve(),'module identity')
    ledger=json.loads((bundle/'ledger.json').read_bytes())
    check(sha((bundle/'ledger.json').read_bytes())==json.loads((bundle/'independent.json').read_bytes())['ledger_sha256'],'ledger')
    old=list(csv.DictReader(io.StringIO(read(kit/'results/rows.csv',recheck.PARENT).decode())))
    refs=read(kit/'frozen/reference.jsonl',pins['frozen/reference.jsonl']).splitlines(keepends=True)
    check(len(old)==len(ledger)==3708,'roster')
    check(R.TAU==F(1,10),'fixed A1 tolerance')
    original=kit/'evidence/raw.txt'
    with original.open('rb') as f:check(hashlib.file_digest(f,'sha256').hexdigest()==pins['evidence/raw.txt'],'original')
    f,gid=recheck.capture(bundle)
    groups=Counter();outcomes=Counter();cross=Counter();npass=Counter();changes=Counter();errors=Counter()
    modes=Counter();toggle=Counter();reg=[];unique=set();seen={};checksets=Counter();maxrec=F(0);worst=[]
    with original.open('rb') as baseline:
        for (i,meta,raw,frame),s,ref in zip(samples(inputs),R.specs(),refs,strict=True):
            proof,pkey=parse(f,i,raw)
            rec=[next(baseline) for _ in range(19)]
            check(R.line(R.info(s))==ref and meta['stored_sha256']==R.info(s)['stored_sha256'],'reference')
            c,target,truth=R.reference(s)
            pk=wireparts(frame)
            gaps,orig=wire.checkwire(s,raw,R.query32(raw),pk)
            check(all(F(p[0],1<<266)==g for p,g in zip(proof,gaps,strict=True)),'logits')
            vs=[v.get(c,F(0)) for v in orig]
            decoded=vs[:4]+list(wire.decoded(pk[1],tuple(pk[3:]),c,16))
            check(vs==decoded,'full decode')
            tags=[x[3] for x in R.canonical(s)]
            cls=policies(proof,tags)
            ev=weights.check(tags,cls,truth)
            check(ev['proof']=='PASS' and ev['center_normalized']=='PASS' and ev['ordered']=='PASS','per-row evidence')
            csum=sum((cls[tag][0]*v for tag,v in zip(tags,vs,strict=True) if v),F(0))
            wsum=sum((cls[tag][0]*v for tag,v in zip(tags,decoded,strict=True) if v),F(0))
            alt=M.progressive_target(s,tags,decoded,truth)
            settings=[]
            for j in range(6):
                k=6*i+j
                prev=old[k];oldrow=rec[9+j];line=f.readline();r=parse_row(line,j)
                mode=r['mode'];fb=int(r['fallback']);ok=r['ok']
                check((prev['index'],prev['mode'],prev['fallback'],prev['stored_sha256'],prev['raw_sha256'],prev['reference_sha256'])==
                      (str(i),mode,str(fb),meta['stored_sha256'],sha(oldrow),sha(ref)),'original join')
                pid=recheck.seal(i,meta,gid,pkey,r,line)
                bound={'index':i,'mode':mode,'fallback':fb,'ok':int(ok),'id':pid}
                expected=dict(zip(bound,ledger[k],strict=True))
                binding=judge.binding(expected,bound)
                check(binding=='PASS','binding')
                att,nn=M.attainable(target,mode)
                check(att==prev['attainable'],'attainability')
                was={'PASS':'accurate','FAIL':'wrong','NA':'refused'}[prev['accuracy']]
                wanted=was!='accurate' and att=='PASS'
                label='NO_DELIVERY';err='';same='';ruling={}
                if ok:
                    y,z,b=[wire.doubles(bytes.fromhex(r[name]),count) for name,count in [('y',64),('z',64),('budget',6)]]
                    acc=M.delivery(target,c,z)
                    ruling=dict(format=M.format_ok(z,mode),accuracy=acc,weight_witness=ev['proof'],
                        **M.link_claims(c,target,y,z,b,csum,wsum,alt))
                    label=judge.eligible(True,ruling,binding)
                    check(set(ruling)==M.MANDATORY and label=='PASS',(k,label,ruling))
                    check(not any(z[:c]+z[c+1:]) and F(nn)==z[c],'nearest vector')
                    npass.update(k1 for k1,v in ruling.items() if v=='PASS')
                    if was=='accurate':
                        same=int(oldrow.split()[-1].decode()==r['z'])
                        changes['prior accurate identical' if same else 'prior accurate changed']+=1
                        if prev['fixture_evidence']=='PASS':changes['retained full evidence']+=1
                        if prev['proxy']=='FAIL':changes['accurate false proxy repaired']+=1
                        if prev['proxy']=='PASS' and prev['w_contains']=='FAIL':changes['accurate bad weights repaired']+=1
                    if target!=(0,0):
                        upper=max(abs(z[c]/t-1) for t in target)
                        err=format(float(upper*100),'.13g')
                        if wanted and upper>maxrec:maxrec=upper;worst=[]
                        if wanted and upper==maxrec:worst.append([i,mode,fb])
                    else:check(not any(z) and b[-1]==0,'true zero')
                else:
                    check(judge.eligible(False,{},binding)=='NO_DELIVERY' and not r['native'] and not r['y'] and not r['z'],'refusal')
                check((att=='PASS')==ok,('coverage difference',k))
                identity=(meta['stored_sha256'],mode,fb)
                state=(ok,r['z'],r['native'],r['budget'],label)
                check(seen.setdefault(identity,state)==state,'duplicate input disagreement')
                settings.append(state)
                if wanted:
                    unique.add(identity)
                    groups[s['family']+' '+was]+=1
                    modes[mode]+=1;toggle['on' if fb else 'off']+=1
                cross[was+' -> '+label]+=1
                outcomes[label]+=1
                reg.append(dict(index=i,name=prev['fixture'],mode=mode,fallback=fb,stored_sha256=meta['stored_sha256'],old=was,
                    old_full=prev['fixture_evidence'],attainable=att,requested=int(wanted),new_full=label,
                    old_accurate_identical=same,active=c,relative_percent_upper=err,proof=pid,reference_sha256=sha(ref),
                    native_sha256=sha(bytes.fromhex(r['native'])) if ok else '',**{key:ruling.get(key,'NA') for key in sorted(M.MANDATORY)}))
            check(settings[::2]==settings[1::2],'fallback effect')
        check(not baseline.read() and not f.read(),'trailing bytes')
    out=dict(recovered=sum(groups.values()),unique_recovered_settings=len(unique),all_unique_settings=len(seen),cohort=groups,formats=modes,fallback=toggle,
        full=outcomes,mandatory_passes=npass,all_transitions=cross,prior_accurate=changes,worst_recovered_percent=float(maxrec*100),
        worst_recovered_rows=worst,worst_recovered_fraction=str(maxrec),source=gid,reference=pins['frozen/reference.jsonl'],original_rows=recheck.PARENT,
        receipt=sha((bundle/'ledger.json').read_bytes()),scope='New full-decode research implementation, recorded synthetic inputs only. Real V72 HOLD.')
    def table(rows):
        tmp=io.StringIO();w=csv.DictWriter(tmp,fieldnames=list(reg[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows);return tmp.getvalue().encode()
    print(json.dumps({k:v for k,v in out.items() if k not in ['worst_recovered_fraction','worst_recovered_rows']},indent=2))
    return {'all_calls.csv':table(reg),'recovered.csv':table(row for row in reg if row['requested']),'verdict.json':(json.dumps(out,indent=2,sort_keys=True)+'\n').encode()}
if __name__=='__main__':
    kit,inputs,bundle=map(Path,sys.argv[1:4])
    outputs=rejudge(kit,inputs,bundle)
    for name,b in outputs.items():
        if len(sys.argv)==5:
            with (Path(sys.argv[4])/name).open('xb') as file:file.write(b)
        else:check((bundle/name).read_bytes()==b,name)
